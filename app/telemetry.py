import json, logging, sys
from logging.handlers import RotatingFileHandler
from datetime import datetime,timezone
class Journal:
    def __init__(self,path,stdout=False):
        if stdout:
            self.logger=logging.Logger(str(path)); self.logger.addHandler(logging.StreamHandler(sys.stdout)); return
        path.parent.mkdir(parents=True,exist_ok=True)
        self.logger=logging.Logger(str(path)); handler=RotatingFileHandler(path,maxBytes=1000000,backupCount=3,encoding='utf-8'); self.logger.addHandler(handler)
    def event(self,rid,layer,event,**meta):
        allowed={'model','input_tokens','output_tokens','cost_usd','seconds','prompt','article_ids','estimated_upper_bytes','reserve','attempt','kind','sources'}
        self.logger.warning(json.dumps(dict(at=datetime.now(timezone.utc).isoformat(),request_id=rid,layer=layer,event=event,**{k:v for k,v in meta.items() if k in allowed}),ensure_ascii=False))
