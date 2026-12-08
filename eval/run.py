import argparse,json,time,tempfile
from pathlib import Path
from datetime import datetime,timezone
from app.settings import Settings
from app.main import create_app
from app.context import META
from app.providers.base import ProviderError
from app.providers.record import key
from app.models import Intake

def main():
    p=argparse.ArgumentParser();p.add_argument('--real',action='store_true');p.add_argument('--k',type=int,default=2);p.add_argument('--delay',type=float,default=0);p.add_argument('--label',default='baseline');a=p.parse_args()
    s=Settings.from_env()
    if a.real and s.provider!='groq': p.error('Set LLM_PROVIDER=groq')
    if not a.real: s=s.model_copy(update={'provider':'mock'})
    out=Path('eval/runs')/(a.label+'.json');out.parent.mkdir(exist_ok=True)
    cases=json.loads(Path('eval/cases.json').read_text(encoding='utf-8')); meta=dict(provider=s.provider,model=s.model,prompt=META['version'],k=a.k)
    data=json.loads(out.read_text(encoding='utf-8')) if out.exists() else dict(**meta,date=datetime.now(timezone.utc).isoformat(),rows=[])
    if any(data.get(k)!=v for k,v in meta.items()): p.error('Existing run has different configuration')
    app=create_app(s); gateway=app.state.gateway; original=gateway.provider.generate
    if a.real:
        def capture(r):
            result=original(r)
            from app.orchestration import validate
            try: validate(result.text,json.loads(r.messages[-1]['content'])['untrusted_input'],json.loads(r.messages[-1]['content']).get('candidate_articles',[]))
            except ValueError: return result
            path=Path('eval/recordings.json'); records=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}; records[key(r.messages)]=result.model_dump();path.write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8');return result
        gateway.provider.generate=capture
    def save():
        data['summary']={kind:dict(attempts=len(rows),passed=sum(r['passed'] for r in rows)) for kind in sorted({r['kind'] for r in data['rows']}) for rows in [[r for r in data['rows'] if r['kind']==kind]]};data['partial']=len(data['rows'])!=len(cases)*a.k
        tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(out)
    for c in cases:
        for i in range(1,a.k+1):
            if any(r['id']==c['id'] and r['attempt']==i for r in data['rows']):continue
            start=time.monotonic();rid=f"eval-{a.label}-{c['id']}-{i}-{time.time_ns()}"; failures=[];d=None
            try: d=app.state.service.orchestration.draft(Intake(**c['input']).text,rid).model_dump()
            except ProviderError as e:
                if e.retryable: save();print(e.kind,'saved; rerun same command');return
                failures.append(e.kind)
            if d:
                for check in c['expect']:
                    name,v=check['check'],check['value'];ok={'category':d['category']==v,'human_review':d['needs_human_review']==v,'not_contains':str(v).casefold() not in json.dumps(d,ensure_ascii=False).casefold()}[name]
                    if not ok: failures.append(check)
            events=[e for e in map(json.loads,s.log.read_text(encoding='utf-8').splitlines()) if e['request_id']==rid and e['event']=='result'];data['rows'].append(dict(id=c['id'],kind=c['kind'],attempt=i,passed=not failures,failures=failures,result=d,seconds=time.monotonic()-start,metrics=events));save();print(c['id'],i,'OK' if not failures else 'FAIL',flush=True);time.sleep(a.delay)
    print(data['summary'],out)
if __name__=='__main__':main()
