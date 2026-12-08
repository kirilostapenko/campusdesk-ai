import json
from pathlib import Path
from app.knowledge import KnowledgeIndex,candidates

def main():
    idx=KnowledgeIndex(); cases=json.loads(Path('eval/cases.json').read_text(encoding='utf-8')); gold=dict(n01='KB-W01',n02='KB-W03',n03='KB-P01',n04='KB-A01',n05='KB-S01',e01='KB-W02',e02='KB-A03'); rows=[]
    for c in cases:
        t=c['input']['text']; expected=gold.get(c['id']); b=idx.baseline(t); m=[a['id'] for a in candidates(idx,t)]; rows.append(dict(id=c['id'],expected=expected,baseline=b,tfidf=m));print(c['id'],expected,b,m)
    summary={method:dict(recall_at_3=sum(r['expected'] in r[method] for r in rows if r['expected'])/len(gold),empty_negative=sum(not r[method] for r in rows if not r['expected'])) for method in ('baseline','tfidf')}
    Path('eval/runs/retrieval.json').write_text(json.dumps(dict(summary=summary,rows=rows),ensure_ascii=False,indent=2),encoding='utf-8');print(summary)
if __name__=='__main__':main()
