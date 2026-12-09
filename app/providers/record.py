import json,hashlib
from pathlib import Path
from app.models import ProviderResult
from .base import ProviderError
PATH=Path('eval/recordings.json')
def key(messages): return hashlib.sha256(json.dumps([{k:v.strip() for k,v in m.items()} for m in messages],ensure_ascii=False,sort_keys=True).encode()).hexdigest()
class RecordProvider:
    def generate(self,r):
        data=json.loads(PATH.read_text(encoding='utf-8')) if PATH.exists() else {}
        if key(r.messages) not in data: raise ProviderError('unavailable','Запис для цього входу відсутній.')
        return ProviderResult.model_validate(data[key(r.messages)])
    def stream(self,r): yield self.generate(r).text
