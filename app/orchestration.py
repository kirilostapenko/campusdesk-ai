from pydantic import ValidationError
from app.models import Structured,Draft
from app.providers.base import ProviderError
class Orchestration:
    def __init__(self,gateway,journal): self.gateway=gateway; self.journal=journal
    def draft(self,text,rid):
        self.journal.event(rid,'orchestration','prepare')
        result=self.gateway.generate([{'role':'system','content':'PR14 mock; no advice.'},{'role':'user','content':text}],rid)
        try:
            data=Structured.model_validate_json(result.text)
            if data.article_ids: raise ValueError('index not loaded')
        except (ValidationError,ValueError): raise ProviderError('invalid_output','Некоректний результат провайдера.') from None
        return Draft(category='unknown',summary=data.summary,references=[],source='mock',missing_information=data.missing_information,warning='ПР14: підставний результат; довідник ще не підключено.')
