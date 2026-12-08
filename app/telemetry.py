import json, threading
from datetime import datetime,timezone
class Journal:
    def __init__(self,path):
        self.path=path; path.parent.mkdir(parents=True,exist_ok=True); self.lock=threading.Lock()
    def event(self,rid,layer,event,**meta):
        with self.lock,self.path.open('a',encoding='utf-8') as f:
            f.write(json.dumps(dict(at=datetime.now(timezone.utc).isoformat(),request_id=rid,layer=layer,event=event,**meta),ensure_ascii=False)+'\n')
