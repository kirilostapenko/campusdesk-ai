import hmac,time,threading,hashlib
from uuid import uuid4
from pathlib import Path
from fastapi import FastAPI,Request,Depends,HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse,HTMLResponse
from app.settings import Settings
from app.context import META
from fastapi.middleware.cors import CORSMiddleware
from app.models import Intake,Record,ErrorEnvelope,Error,Edit
from app.storage import Storage
from app.telemetry import Journal
from app.gateway import Gateway
from app.orchestration import Orchestration
from app.service import Service
from app.providers.base import ProviderError

def create_app(settings=None):
    s=settings or Settings.from_env(); db=Storage(s.db); journal=Journal(s.log, stdout=s.app_env=='production'); gateway=Gateway(s,journal); service=Service(db,Orchestration(gateway,journal),journal); start=time.monotonic()
    app=FastAPI(title='CampusDesk AI',version=s.version,docs_url=None if s.app_env=='production' else '/docs',redoc_url=None if s.app_env=='production' else '/redoc',openapi_url=None if s.app_env=='production' else '/openapi.json'); app.state.service=service; app.state.gateway=gateway
    if s.cors_origin: app.add_middleware(CORSMiddleware,allow_origins=[s.cors_origin],allow_methods=['GET','POST','PATCH'],allow_headers=['Authorization','Content-Type','Idempotency-Key'])
    @app.get('/version')
    def version(): return {'commit':s.commit,'model':s.model,'prompt':META['version'],'version':s.version,'provider':s.provider}
    @app.get('/health/live')
    def live(): return {'status':'ok'}
    def error(req,kind,message,status,retryable=False):
        return JSONResponse(ErrorEnvelope(error=Error(kind=kind,message=message,retryable=retryable,request_id=req.state.rid)).model_dump(),status_code=status)
    @app.middleware('http')
    async def identity(req,call_next):
        req.state.rid=uuid4().hex; journal.event(req.state.rid,'controller','request')
        try: response=await call_next(req)
        except Exception: response=error(req,'internal','Внутрішня помилка.',500)
        response.headers['X-Request-ID']=req.state.rid; return response
    @app.exception_handler(RequestValidationError)
    async def validation(req,exc):
        response=error(req,'validation','Некоректний вхід.',422)
        import json
        data=json.loads(response.body); data['error']['fields']=[{'field':str(e['loc'][-1]),'message':'Перевірте довжину та формат поля.'} for e in exc.errors()]
        return JSONResponse(data,status_code=422)
    @app.exception_handler(HTTPException)
    async def http_error(req,exc): return error(req,'unauthorized' if exc.status_code==401 else 'not_found','Доступ заборонено.' if exc.status_code==401 else 'Не знайдено.',exc.status_code)
    @app.exception_handler(ProviderError)
    async def provider_error(req,exc):
        r=error(req,exc.kind,exc.message,{'timeout':504,'rate_limit':429,'busy':429,'local_rate_limit':429,'unavailable':503,'invalid_output':502}.get(exc.kind,503),exc.retryable)
        if exc.retry_after: r.headers['Retry-After']=str(int(exc.retry_after+0.999))
        return r
    def owner(req:Request):
        if not hmac.compare_digest(req.headers.get('Authorization','').encode(),('Bearer '+s.token.get_secret_value()).encode()): raise HTTPException(401)
        return 'demo-operator'
    @app.get('/',response_class=HTMLResponse)
    def ui(): return Path(__file__).with_name('static').joinpath('index.html').read_text(encoding='utf-8').replace('value="local-demo-only"','value=""') if s.app_env=='production' else Path(__file__).with_name('static').joinpath('index.html').read_text(encoding='utf-8')
    @app.get('/health/ready')
    @app.get('/api/health')
    def health():
        ok=db.healthy(); return JSONResponse(dict(status='ok' if ok else 'degraded',version=s.version,provider=s.provider,model=s.model,mode=s.provider,storage='ok' if ok else 'error',extra={'index':'loaded','circuit':'open' if gateway.open_until>time.monotonic() else 'half_open' if gateway.open_until else 'closed','ai_enabled':s.ai_enabled},uptime_s=int(time.monotonic()-start)),status_code=200 if ok else 503)
    lock=threading.Lock(); rate_lock=threading.Lock(); requests={}
    with db.connect() as c: c.execute('CREATE TABLE IF NOT EXISTS idempotency(owner TEXT, key TEXT, digest TEXT, id TEXT, PRIMARY KEY(owner,key))')
    @app.get('/api/ui-config')
    def config():
        field=Intake.model_json_schema()['properties']['text']
        return {'min':field['minLength'],'max':field['maxLength'],'provider':s.provider}
    @app.get('/api/drafts',response_model=list[Record])
    def history(user=Depends(owner)): return db.list(user)
    @app.patch('/api/drafts/{id}',response_model=Record)
    def edit(id:str,body:Edit,req:Request,user=Depends(owner)):
        try: record=db.change(user,id,body.summary)
        except ValueError: return error(req,'conflict','Підтверджену заявку не можна редагувати.',409)
        if not record: raise HTTPException(404)
        return record
    @app.post('/api/drafts/{id}/confirm',response_model=Record)
    def confirm(id:str,user=Depends(owner)):
        record=db.change(user,id)
        if not record: raise HTTPException(404)
        return record
    @app.post('/api/drafts',response_model=Record,status_code=201)
    def create(body:Intake,req:Request,user=Depends(owner)):
        with rate_lock:
            now=time.monotonic(); recent=[t for t in requests.get(user,[]) if now-t<60]
            if len(recent)>=s.user_rpm: raise ProviderError('local_rate_limit','Локальний ліміт запитів.',True,60-(now-recent[0]))
            requests[user]=recent+[now]
        key=req.headers.get('Idempotency-Key')
        if not key: return service.create(body,user,req.state.rid)
        if len(key)>128: return error(req,'validation','Некоректний ключ повтору.',422)
        digest=hashlib.sha256(body.text.encode()).hexdigest()
        with lock:
            with db.connect() as c: row=c.execute('SELECT digest,id FROM idempotency WHERE owner=? AND key=?',(user,key)).fetchone()
            if row:
                if row[0]!=digest: return error(req,'conflict','Ключ вже використано для іншого тексту.',409)
                return db.get(user,row[1])
            record=service.create(body,user,req.state.rid)
            with db.connect() as c: c.execute('INSERT INTO idempotency VALUES(?,?,?,?)',(user,key,digest,record.id))
            return record
    @app.get('/api/drafts/{id}',response_model=Record)
    def get(id:str,user=Depends(owner)):
        record=db.get(user,id)
        if not record: raise HTTPException(404)
        return record
    return app
