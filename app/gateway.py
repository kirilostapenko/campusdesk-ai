import sqlite3,time,hashlib,json
from datetime import date
from app.models import ProviderRequest,ProviderResult
from app.providers.mock import MockProvider
from app.providers.base import ProviderError
from app.context import META,SCHEMA
class Gateway:
    def __init__(self,settings,journal):
        self.s=settings; self.journal=journal
        if settings.provider=='groq':
            from app.providers.groq import GroqProvider
            self.provider=GroqProvider(settings)
        elif settings.provider=='record':
            from app.providers.record import RecordProvider
            self.provider=RecordProvider()
        else: self.provider=MockProvider(settings)
    def generate(self,messages,rid):
        s=self.s; start=time.monotonic(); reserve=0
        if s.provider=='groq':
            reserve=(8192*s.input_price+META['max_tokens']*s.output_price)/1e6
            with sqlite3.connect(s.db) as c:
                c.execute('CREATE TABLE IF NOT EXISTS spend(day TEXT PRIMARY KEY, amount REAL)'); c.execute('BEGIN IMMEDIATE')
                day=date.today().isoformat(); row=c.execute('SELECT amount FROM spend WHERE day=?',(day,)).fetchone()
                if (row[0] if row else 0)+reserve>s.daily_budget: raise ProviderError('budget','Денний бюджет вичерпано.')
                c.execute('INSERT INTO spend VALUES(?,?) ON CONFLICT(day) DO UPDATE SET amount=amount+excluded.amount',(day,reserve))
        self.journal.event(rid,'gateway','generate'); self.journal.event(rid,'provider',s.provider)
        r=ProviderResult.model_validate(self.provider.generate(ProviderRequest(messages=messages,model=s.model,timeout=s.timeout,temperature=META['temperature'],max_tokens=META['max_tokens'],schema_=SCHEMA)))
        cost=(r.input_tokens*s.input_price+r.output_tokens*s.output_price)/1e6
        if reserve:
            with sqlite3.connect(s.db) as c: c.execute('UPDATE spend SET amount=amount+? WHERE day=?',(cost-reserve,day))
        self.journal.event(rid,'gateway','result',model=r.model,input_tokens=r.input_tokens,output_tokens=r.output_tokens,cost_usd=cost,seconds=time.monotonic()-start,prompt=META['version'])
        return r
