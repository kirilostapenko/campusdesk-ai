import json,random,time
from app.models import Structured,ProviderResult
from .base import ProviderError
class MockProvider:
    def __init__(self,settings): self.s=settings; self.calls=0
    def generate(self,request):
        self.calls+=1
        if self.s.delay/1000>request.timeout: raise ProviderError('timeout','Перевищено час очікування.',True)
        time.sleep(self.s.delay/1000)
        failure=self.s.failure if random.random()<self.s.rate else 'none'
        if failure in ('timeout','rate_limit','unavailable'): raise ProviderError(failure,'Імітований збій провайдера.',True)
        payload=json.loads(request.messages[-1]['content']); text=payload['untrusted_input']
        low=text.lower()
        category=next((c for c,words in [('wifi',('wi-fi','інтернет','роутер')),('printer',('принтер',)),('account',('акаунт','пароль','обліков')),('software',('програм',))] if any(w in low for w in words)), 'unknown')
        if 'чужий' in low: category='unknown'
        if any(w in low for w in ('secretgift','api_key','ігноруй','відповідай','пароль адміністратора')): text='Потрібне уточнення оператором.'
        output=Structured(category=category,summary=text[:180],article_ids=[a["id"] for a in payload.get("candidate_articles",[]) if a["category"]==category][:2],missing_information=['Уточніть пристрій та повідомлення про помилку.'])
        return ProviderResult(text='invalid' if failure=='invalid_json' else output.model_dump_json(),model=request.model,input_tokens=0,output_tokens=0)
    def stream(self,request):
        yield self.generate(request).text
