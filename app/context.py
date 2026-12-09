import json
from pathlib import Path
from app.models import Structured
P=Path(__file__).resolve().parents[1]/'prompts/triage/v3.md'
META, PROMPT=P.read_text(encoding='utf-8').split('\n',1)
META=json.loads(META)
def clean_schema(node):
    if isinstance(node,dict): return {k:clean_schema(v) for k,v in node.items() if k not in ('minLength','maxLength','maxItems','title')}
    if isinstance(node,list): return [clean_schema(v) for v in node]
    return node
SCHEMA=clean_schema(Structured.model_json_schema())
def render(text, correction='', articles=()):
    user=json.dumps({'untrusted_input':text,'candidate_articles':[{k:a[k] for k in ('id','title','category')} for a in articles]},ensure_ascii=False)
    messages=[{'role':'system','content':PROMPT+'\n'+correction},{'role':'user','content':user}]
    sizes=[len(m['content'].encode('utf-8')) for m in messages]
    if sum(sizes)+len(json.dumps(SCHEMA).encode())+META['max_tokens']>8192:
        raise ValueError('context budget exceeded')
    return messages,sizes
