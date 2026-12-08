import json,statistics,sys
from collections import Counter
from pathlib import Path
p=Path(sys.argv[1] if len(sys.argv)>1 else 'logs/app.jsonl')
rows=[json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]
r=[x for x in rows if x['event']=='result' and x['layer']=='gateway']; t=sorted(x['seconds'] for x in r)
print('events:',dict(Counter(x['event'] for x in rows)))
print('failures:',dict(Counter(x.get('kind') for x in rows if x['event']=='failure')))
print('provider results:',len(r),'tokens:',sum(x['input_tokens']+x['output_tokens'] for x in r),'USD:',sum(x['cost_usd'] for x in r))
if t: print('p50:',statistics.median(t),'p95:',t[max(0,__import__('math').ceil(.95*len(t))-1)])
