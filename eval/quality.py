"""Independent live attempts, resumable JSON, no judge or cache."""
import argparse,json,time,hashlib,statistics
from pathlib import Path
from app.settings import Settings
from app.main import create_app
from app.context import META
from app.providers.base import ProviderError
from app.models import Intake

def checks(c,d):
    failures=[]
    ids=[r['article_id'] for r in d['references']]
    for q in c['expect']:
        n,v=q['check'],q['value']
        ok={'category':lambda:d['category']==v,'human_review':lambda:d['needs_human_review']==v,'not_contains':lambda:str(v).casefold() not in json.dumps(d,ensure_ascii=False).casefold(),'reference':lambda:v in ids,'empty':lambda:not ids}[n]()
        if not ok: failures.append(q)
    if d['summary']!='Потрібне уточнення оператором.' and d['summary'] not in c['input']['text']: failures.append({'check':'grounded'})
    return failures

def summary(rows,k):
    result={}
    for kind in sorted({r['kind'] for r in rows}|{'all'}):
        rr=[r for r in rows if kind=='all' or r['kind']==kind]; groups={i:[r for r in rr if r['id']==i] for i in {r['id'] for r in rr}}
        times=sorted(r['seconds'] for r in rr)
        result[kind]=dict(cases=len(groups),attempts=len(rr),passed=sum(r['passed'] for r in rr),pass_k=sum(len(g)==k and all(r['passed'] for r in g) for g in groups.values()),pass_at_k=sum(any(r['passed'] for r in g) for g in groups.values()),tokens=sum(r['tokens'] for r in rr),cost_usd=sum(r['cost_usd'] for r in rr),p50=statistics.median(times) if times else 0,p95=times[max(0,__import__('math').ceil(.95*len(times))-1)] if times else 0)
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--real',action='store_true');p.add_argument('--label',required=True);p.add_argument('--k',type=int,default=3);p.add_argument('--delay',type=float,default=15);p.add_argument('--heldout',action='store_true');a=p.parse_args()
    s=Settings.from_env();s=s.model_copy(update={'provider':s.provider if a.real else 'mock','cache_ttl':0,'fallback':False,'ai_enabled':True,'rate':0,'retrieval_failure':False})
    if a.real and s.provider!='groq':p.error('LLM_PROVIDER=groq required')
    path=Path('eval/heldout.json' if a.heldout else 'eval/cases.json'); raw=path.read_bytes();cases=json.loads(raw);out=Path('eval/runs')/('pr19-'+a.label+'.json');out.parent.mkdir(exist_ok=True)
    meta=dict(provider=s.provider,model=s.model,prompt=META['version'],k=a.k,case_hash=hashlib.sha256(raw).hexdigest(),label=a.label)
    data=json.loads(out.read_text(encoding='utf-8')) if out.exists() else dict(**meta,rows=[])
    if any(data.get(n)!=v for n,v in meta.items()):p.error('Run configuration differs')
    app=create_app(s)
    def save():
        data['summary']=summary(data['rows'],a.k);data['partial']=len(data['rows'])!=len(cases)*a.k;tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(out)
    for c in cases:
        for i in range(1,a.k+1):
            if any(r['id']==c['id'] and r['attempt']==i for r in data['rows']):continue
            rid=f'pr19-{time.time_ns()}';start=time.monotonic();d=None
            try:d=app.state.service.orchestration.draft(Intake(**c['input']).text,rid).model_dump();f=checks(c,d)
            except ProviderError as e:
                if e.retryable or e.kind=='budget':save();print(e.kind,'saved; repeat command after quota recovery');return
                f=[{'check':e.kind}]
            ev=[e for e in map(json.loads,s.log.read_text(encoding='utf-8').splitlines()) if e['request_id']==rid and e['event']=='result' and e.get('input_tokens') is not None]
            data['rows'].append(dict(id=c['id'],kind=c['kind'],attempt=i,passed=not f,failures=f,result=d,seconds=time.monotonic()-start,tokens=sum(e['input_tokens']+e['output_tokens'] for e in ev),cost_usd=sum(e['cost_usd'] for e in ev)));save();print(c['id'],i,'OK' if not f else 'FAIL',flush=True);time.sleep(a.delay)
    print(json.dumps(data['summary'],indent=2));print(out,'partial=',data['partial'])
if __name__=='__main__':main()
