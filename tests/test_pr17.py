from fastapi.testclient import TestClient
from app.main import create_app
from app.settings import Settings
H={'Authorization':'Bearer local-demo-only','Idempotency-Key':'test-key'}
TEXT='Не працює Wi-Fi на ноутбуці в аудиторії.'
def test_full_path(tmp_path):
    s=Settings(db=tmp_path/'db',log=tmp_path/'log')
    c=TestClient(create_app(s))
    r=c.post('/api/drafts',json={'text':TEXT},headers=H); assert r.status_code==201
    id=r.json()['id']; url='/api/drafts/'+id
    assert c.post('/api/drafts',json={'text':TEXT},headers=H).json()['id']==id
    assert c.post('/api/drafts',json={'text':TEXT+' Інше'},headers=H).status_code==409
    assert c.patch(url,json={'summary':''},headers=H).status_code==422
    assert c.patch(url,json={'summary':'Уточнено оператором'},headers=H).json()['original_summary']==r.json()['draft']['summary']
    assert c.post(url+'/confirm').status_code==401
    a=c.post(url+'/confirm',headers=H).json(); assert a['status']=='confirmed'
    assert c.post(url+'/confirm',headers=H).json()==a
    assert c.patch(url,json={'summary':'Інше'},headers=H).status_code==409
    c=TestClient(create_app(s)); assert c.get('/api/drafts',headers=H).json()==[a]
def test_failure_path(tmp_path):
    c=TestClient(create_app(Settings(db=tmp_path/'db',log=tmp_path/'log',failure='timeout',rate=1)))
    r=c.post('/api/drafts',json={'text':TEXT},headers=H); assert r.status_code==504
    assert r.json()['error']['request_id']==r.headers['X-Request-ID']
    assert c.get('/api/drafts',headers=H).json()==[]
