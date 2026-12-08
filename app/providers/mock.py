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
        text=request.messages[-1]['content']
        output=Structured(summary=text[:180],article_ids=[],missing_information=['Уточніть пристрій та повідомлення про помилку.'])
        return ProviderResult(text='invalid' if failure=='invalid_json' else output.model_dump_json(),model=request.model,input_tokens=0,output_tokens=0)
    def stream(self,request):
        yield self.generate(request).text
