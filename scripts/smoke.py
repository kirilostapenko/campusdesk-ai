import argparse, os, httpx

def main():
    p=argparse.ArgumentParser(); p.add_argument('url'); p.add_argument('--provider',choices=['mock','groq'],default='mock'); a=p.parse_args()
    token=os.environ.get('DEMO_TOKEN') or os.environ.get('ACCESS_TOKEN') or ('local-demo-only' if a.url.startswith('http://127.0.0.1:') else '')
    if not token: p.error('Set DEMO_TOKEN')
    with httpx.Client(base_url=a.url,timeout=60) as c:
        assert c.get('/health/ready').status_code==200
        v=c.get('/version').json(); assert v['prompt']=='triage-v3' and v['provider']==a.provider; print('Version:',v)
        assert c.get('/api/drafts').status_code==401
        assert c.post('/api/drafts',json={'text':'Не працює Wi-Fi на ноутбуці.'}).status_code==401
        c.headers['Authorization']='Bearer '+token
        assert c.post('/api/drafts',json={'text':'x'}).status_code==422
        for text in ['Не працює Wi-Fi на ноутбуці.','Принтер не друкує документ.','Забув пароль навчального акаунта.']:
            r=c.post('/api/drafts',json={'text':text}); assert r.status_code==201,(r.status_code,r.text); d=r.json(); assert d['draft']['source']==a.provider and d['draft']['needs_human_review']; assert c.get('/api/drafts/'+d['id']).status_code==200; print('OK',d['id'],r.headers.get('X-Request-ID'))
        assert 'CampusDesk AI' in c.get('/').text
    print('Smoke passed; inspect UI and platform logs manually')
if __name__=='__main__': main()
