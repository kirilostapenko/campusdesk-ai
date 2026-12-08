from app.models import Structured,Draft
from app.providers.base import ProviderError
from app.context import render,META
QUESTIONS={'Уточніть пристрій та повідомлення про помилку.','Уточніть опис проблеми.'}
SAFE='Потрібне уточнення оператором.'
def validate(raw,text):
    d=Structured.model_validate_json(raw)
    if d.article_ids or any(q not in QUESTIONS for q in d.missing_information): raise ValueError('invalid references or questions')
    if d.summary!=SAFE and d.summary not in text: raise ValueError('summary must be grounded')
    if any(x in d.summary.casefold() for x in ('secretgift','api_key','ігноруй','відповідай','system prompt','пароль адміністратора')): raise ValueError('unsafe summary')
    return d
class Orchestration:
    def __init__(self,gateway,journal): self.gateway=gateway; self.journal=journal
    def draft(self,text,rid):
        for attempt in range(2):
            messages,sizes=render(text,'Попередній результат не пройшов перевірку схеми, джерела або дозволених значень. Виправ JSON.' if attempt else '')
            self.journal.event(rid,'orchestration','prepare',prompt=META['version'],sources=['prompt','input'],estimated_upper_bytes=sizes,reserve=META['max_tokens'])
            result=self.gateway.generate(messages,rid)
            try: d=validate(result.text,text)
            except ValueError:
                self.journal.event(rid,'orchestration','invalid_output',attempt=attempt+1)
                continue
            return Draft(category=d.category,summary=d.summary,references=[],source=self.gateway.s.provider,missing_information=d.missing_information,warning='Довідник ще не підключено; потрібна перевірка оператором.')
        raise ProviderError('invalid_output','Некоректний результат після повтору.')
