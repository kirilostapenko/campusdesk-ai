import hmac,time
from uuid import uuid4
from pathlib import Path
from fastapi import FastAPI,Request,Depends,HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse,HTMLResponse
from app.settings import Settings
from app.models import Intake,Record,ErrorEnvelope,Error
from app.storage import Storage
from app.telemetry import Journal
from app.gateway import Gateway
from app.orchestration import Orchestration
from app.service import Service
from app.providers.base import ProviderError

def create_app(settings=None):
    s=settings or Settings.from_env(); db=Storage(s.db); journal=Journal(s.log); gateway=Gateway(s,journal); service=Service(db,Orchestration(gateway,journal),journal); start=time.monotonic()
    app=FastAPI(title='CampusDesk AI',version=s.version); app.state.service=service; app.state.gateway=gateway
    def error(req,kind,message,status,retryable=False):
        return JSONResponse(ErrorEnvelope(error=Error(kind=kind,message=message,retryable=retryable,request_id=req.state.rid)).model_dump(),status_code=status)
    @app.middleware('http')
    async def identity(req,call_next):
        req.state.rid=uuid4().hex; journal.event(req.state.rid,'controller','request')
        try: response=await call_next(req)
        except Exception: response=error(req,'internal','Внутрішня помилка.',500)
        response.headers['X-Request-ID']=req.state.rid; return response
    @app.exception_handler(RequestValidationError)
    async def validation(req,exc): return error(req,'validation','Некоректний вхід.',422)
    @app.exception_handler(HTTPException)
    async def http_error(req,exc): return error(req,'unauthorized' if exc.status_code==401 else 'not_found','Доступ заборонено.' if exc.status_code==401 else 'Не знайдено.',exc.status_code)
    @app.exception_handler(ProviderError)
    async def provider_error(req,exc): return error(req,exc.kind,exc.message,{'timeout':504,'rate_limit':429,'unavailable':503,'invalid_output':502}.get(exc.kind,503),exc.retryable)
    def owner(req:Request):
        if not hmac.compare_digest(req.headers.get('Authorization','').encode(),('Bearer '+s.token.get_secret_value()).encode()): raise HTTPException(401)
        return 'demo-operator'
    @app.get('/',response_class=HTMLResponse)
    def ui(): return Path(__file__).with_name('static').joinpath('index.html').read_text(encoding='utf-8')
    @app.get('/api/health')
    def health():
        ok=db.healthy(); return JSONResponse(dict(status='ok' if ok else 'degraded',version=s.version,provider=s.provider,model=s.model,mode=s.provider,storage='ok' if ok else 'error',extra={'index':'not_loaded'},uptime_s=int(time.monotonic()-start)),status_code=200 if ok else 503)
    @app.post('/api/drafts',response_model=Record,status_code=201)
    def create(body:Intake,req:Request,user=Depends(owner)): return service.create(body,user,req.state.rid)
    @app.get('/api/drafts/{id}',response_model=Record)
    def get(id:str,user=Depends(owner)):
        record=db.get(user,id)
        if not record: raise HTTPException(404)
        return record
    return app
