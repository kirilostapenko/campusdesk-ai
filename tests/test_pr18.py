from fastapi.testclient import TestClient
from app.main import create_app
from app.settings import Settings
from app.context import render
H={'Authorization':'Bearer local-demo-only'}
T='Не працює Wi-Fi на ноутбуці в аудиторії.'
def build(p,**kw): return create_app(Settings(db=p/'db',log=p/'log',**kw))
def test_cache(tmp_path):
    a=build(tmp_path); g=a.state.gateway; m,_=render(T)
    g.generate(m,'1','a'); g.generate(m,'2','a'); assert g.provider.calls==1
    g.generate(m,'3','b'); g.generate(m,'4','a',bypass=True); assert g.provider.calls==3
    assert T not in (tmp_path/'log').read_text(); assert 'local-demo-only' not in (tmp_path/'log').read_text()
def test_breaker(tmp_path):
    a=build(tmp_path,failure='unavailable',rate=1,fallback=True); c=TestClient(a)
    for _ in range(3): assert c.post('/api/drafts',headers=H,json={'text':T}).json()['draft']['source']=='fallback'
    assert a.state.gateway.provider.calls==3
    assert c.get('/api/health').json()['extra']['circuit']=='open'
def test_disabled(tmp_path):
    a=build(tmp_path,ai_enabled=False); c=TestClient(a)
    assert c.post('/api/drafts',headers=H,json={'text':T}).json()['draft']['source']=='fallback'; assert a.state.gateway.provider.calls==0
def test_limit(tmp_path):
    c=TestClient(build(tmp_path,user_rpm=1)); c.post('/api/drafts',headers=H,json={'text':T}); r=c.post('/api/drafts',headers=H,json={'text':T}); assert r.status_code==429 and 'Retry-After' in r.headers
def test_retrieval(tmp_path):
    c=TestClient(build(tmp_path,retrieval_failure=True)); assert c.post('/api/drafts',headers=H,json={'text':T}).json()['draft']['references']==[]
