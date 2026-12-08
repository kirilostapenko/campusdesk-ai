import sqlite3,time,hashlib,json,random,threading
from datetime import date
from app.models import ProviderRequest,ProviderResult
from app.providers.mock import MockProvider
from app.providers.base import ProviderError
from app.context import META,SCHEMA
class Gateway:
    def __init__(self,settings,journal):
        self.s=settings; self.journal=journal
        self.lock=threading.Lock(); self.slots=threading.BoundedSemaphore(settings.concurrency); self.cache={}; self.failures=0; self.open_until=0; self.half_open=False
        if settings.provider=='groq':
            from app.providers.groq import GroqProvider
            self.provider=GroqProvider(settings)
        elif settings.provider=='record':
            from app.providers.record import RecordProvider
            self.provider=RecordProvider()
        else: self.provider=MockProvider(settings)
    def generate(self,messages,rid,owner='demo-operator',bypass=False,deadline=None):
        s=self.s; deadline=deadline or time.monotonic()+s.deadline
        if not s.ai_enabled: raise ProviderError('disabled','AI вимкнено.')
        key=hashlib.sha256(json.dumps([owner,s.provider,s.model,META,SCHEMA,messages],sort_keys=True).encode()).hexdigest()
        with self.lock:
            now=time.monotonic(); self.cache={k:v for k,v in self.cache.items() if v[0]>now}
            if not bypass and key in self.cache:
                self.journal.event(rid,'gateway','cache_hit'); return self.cache[key][1]
            if self.open_until>now or self.half_open: raise ProviderError('unavailable','Запобіжник відкритий.',True)
            if self.open_until: self.half_open=True
        if not self.slots.acquire(False):
            with self.lock: self.half_open=False
            raise ProviderError('busy','Забагато одночасних запитів.',True,1)
        try:
            for attempt in range(s.attempts):
                remaining=deadline-time.monotonic()
                if remaining<=0: raise ProviderError('timeout','Дедлайн вичерпано.',True)
                try:
                    result=self._once(messages,rid,min(s.timeout,remaining))
                    with self.lock:
                        self.failures=0; self.open_until=0
                        if s.cache_ttl>0 and len(self.cache)<256: self.cache[key]=(time.monotonic()+s.cache_ttl,result)
                    return result
                except ProviderError as e:
                    self.journal.event(rid,'gateway','failure',kind=e.kind,attempt=attempt+1)
                    if e.kind in ('timeout','unavailable'):
                        with self.lock:
                            self.failures+=1
                            if self.failures>=3: self.open_until=time.monotonic()+30
                    wait=max(e.retry_after,0.25*2**attempt+random.uniform(0,0.1))
                    if not e.retryable or attempt+1>=s.attempts or time.monotonic()+wait>=deadline or self.open_until>time.monotonic(): raise
                    self.journal.event(rid,'gateway','retry',attempt=attempt+1,seconds=wait); time.sleep(wait)
        finally:
            with self.lock: self.half_open=False
            self.slots.release()
    def _once(self,messages,rid,timeout):
        s=self.s; start=time.monotonic(); reserve=0
        if s.provider=='groq':
            reserve=(8192*s.input_price+META['max_tokens']*s.output_price)/1e6
            with sqlite3.connect(s.db) as c:
                c.execute('CREATE TABLE IF NOT EXISTS spend(day TEXT PRIMARY KEY, amount REAL)'); c.execute('CREATE TABLE IF NOT EXISTS token_spend(day TEXT PRIMARY KEY, amount INTEGER)'); c.execute('BEGIN IMMEDIATE')
                day=date.today().isoformat(); row=c.execute('SELECT amount FROM spend WHERE day=?',(day,)).fetchone()
                if (row[0] if row else 0)+reserve>s.daily_budget: raise ProviderError('budget','Денний бюджет вичерпано.')
                tokens=8192+META['max_tokens']; t=c.execute('SELECT amount FROM token_spend WHERE day=?',(day,)).fetchone()
                if (t[0] if t else 0)+tokens>s.daily_tokens: raise ProviderError('budget','Денний бюджет токенів вичерпано.')
                c.execute('INSERT INTO token_spend VALUES(?,?) ON CONFLICT(day) DO UPDATE SET amount=amount+excluded.amount',(day,tokens))
                c.execute('INSERT INTO spend VALUES(?,?) ON CONFLICT(day) DO UPDATE SET amount=amount+excluded.amount',(day,reserve))
        self.journal.event(rid,'gateway','generate'); self.journal.event(rid,'provider',s.provider)
        r=ProviderResult.model_validate(self.provider.generate(ProviderRequest(messages=messages,model=s.model,timeout=timeout,temperature=META['temperature'],max_tokens=META['max_tokens'],schema_=SCHEMA)))
        cost=(r.input_tokens*s.input_price+r.output_tokens*s.output_price)/1e6
        if reserve:
            with sqlite3.connect(s.db) as c:
                c.execute('UPDATE spend SET amount=amount+? WHERE day=?',(cost-reserve,day)); c.execute('UPDATE token_spend SET amount=amount+? WHERE day=?',(r.input_tokens+r.output_tokens-tokens,day))
        self.journal.event(rid,'gateway','result',model=r.model,input_tokens=r.input_tokens,output_tokens=r.output_tokens,cost_usd=cost,seconds=time.monotonic()-start,prompt=META['version'])
        return r
