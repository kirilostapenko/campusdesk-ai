import pytest, sqlite3
from fastapi.testclient import TestClient
from app.main import create_app
from app.settings import Settings
from app.init_data import main

def test_production(tmp_path,monkeypatch):
    for k,v in {'APP_ENV':'production','DEMO_TOKEN':'a'*32,'DATA_DIR':str(tmp_path),'CORS_ORIGIN':'https://example.org','LLM_PROVIDER':'mock','APP_COMMIT':'test'}.items(): monkeypatch.setenv(k,v)
    main(); main(); s=Settings.from_env(); c=TestClient(create_app(s)); assert c.get('/health/ready').status_code==200; assert c.get('/version').json()['prompt']=='triage-v3'; assert c.get('/docs').status_code==404; assert c.get('/api/drafts').status_code==401; assert 'value="local-demo-only"' not in c.get('/').text
    headers={'Authorization':'Bearer '+'a'*32}; r=c.post('/api/drafts',headers=headers,json={'text':'Не працює Wi-Fi на ноутбуці.'}); assert r.status_code==201
    with sqlite3.connect(s.db) as db: db.execute("INSERT INTO spend VALUES('2026-01-01',0.01)")
    c=TestClient(create_app(s)); assert c.get('/api/drafts/'+r.json()['id'],headers=headers).status_code==200
    with sqlite3.connect(s.db) as db: assert db.execute('SELECT amount FROM spend').fetchone()[0]==0.01
    monkeypatch.setenv('DEMO_TOKEN','short');
    with pytest.raises(RuntimeError,match='DEMO_TOKEN'): Settings.from_env()
