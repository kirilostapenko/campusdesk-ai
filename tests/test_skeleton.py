import json
from fastapi.testclient import TestClient
from app.main import create_app
from app.settings import Settings
from app.models import Intake

def build(tmp_path,**kw): return create_app(Settings(db=tmp_path/'db.sqlite',log=tmp_path/'app.jsonl',**kw))
headers={'Authorization':'Bearer local-demo-only'}
text='Не працює Wi-Fi на ноутбуці.'
def test_api(tmp_path):
    app=build(tmp_path); c=TestClient(app); r=c.post('/api/drafts',json={'text':text},headers=headers); assert r.status_code==201
    assert r.json()['draft']['summary']==text
    assert c.get('/api/drafts/'+r.json()['id'],headers=headers).json()==r.json()
    assert c.get('/api/drafts/'+r.json()['id']).status_code==401
    rid=r.headers['X-Request-ID']; layers={x['layer'] for x in map(json.loads,(tmp_path/'app.jsonl').read_text().splitlines()) if x['request_id']==rid}; assert layers=={'controller','service','orchestration','gateway','provider','storage','retrieval'}
def test_service(tmp_path):
    app=build(tmp_path); assert app.state.service.create(Intake(text=text),'demo-operator','test').draft.summary==text
    assert app.state.service.create(Intake(text='Інша проблема з обліковим записом'),'demo-operator','test2').draft.summary!=text
def test_failure(tmp_path):
    c=TestClient(build(tmp_path,failure='rate_limit',rate=1)); r=c.post('/api/drafts',json={'text':text},headers=headers); assert r.status_code==429; assert r.json()['error']['retryable']; assert r.json()['error']['request_id']==r.headers['X-Request-ID']
def test_health(tmp_path):
    app=build(tmp_path,api_key='secret-test-key'); c=TestClient(app); r=c.get('/api/health'); assert r.json()['storage']=='ok'; assert app.state.gateway.provider.calls==0; assert 'secret-test-key' not in r.text+(tmp_path/'app.jsonl').read_text()
def test_invalid_output(tmp_path):
    c=TestClient(build(tmp_path,failure='invalid_json',rate=1)); assert c.post('/api/drafts',json={'text':text},headers=headers).status_code==502
