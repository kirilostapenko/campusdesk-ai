from pathlib import Path
from pydantic import BaseModel, Field, SecretStr
from typing import Literal
from dotenv import dotenv_values
import os
class Settings(BaseModel):
    provider:Literal['mock','groq','record']='mock'
    model:str='mock-v1'
    api_key:SecretStr=SecretStr('')
    base_url:str='https://api.groq.com/openai/v1'
    timeout:float=Field(default=10,gt=0,le=60)
    delay:int=Field(default=0,ge=0,le=60000)
    failure:Literal['none','timeout','rate_limit','unavailable','invalid_json']='none'
    rate:float=Field(default=0,ge=0,le=1)
    db:Path=Path('state/campusdesk.sqlite3')
    log:Path=Path('logs/app.jsonl')
    version:str='0.20.0'
    app_env:Literal['development','production']='development'
    host:str='127.0.0.1'
    port:int=Field(default=8000,ge=1,le=65535)
    cors_origin:str=''
    commit:str='local'
    ai_enabled:bool=True
    fallback:bool=False
    cache_ttl:int=120
    attempts:int=Field(default=2,ge=1,le=3)
    deadline:float=Field(default=25,gt=0)
    daily_tokens:int=Field(default=180000,gt=0)
    user_rpm:int=Field(default=20,gt=0)
    concurrency:int=Field(default=2,gt=0)
    retrieval_failure:bool=False
    daily_budget:float=Field(default=1,gt=0)
    input_price:float=Field(default=0.075,ge=0)
    output_price:float=Field(default=0.30,ge=0)
    token:SecretStr=SecretStr('local-demo-only')
    @classmethod
    def from_env(cls):
        env={**dotenv_values('.env'),**os.environ}
        names=dict(app_env='APP_ENV',host='HOST',port='PORT',cors_origin='CORS_ORIGIN',commit='APP_COMMIT',ai_enabled='AI_ENABLED',fallback='AI_FALLBACK',cache_ttl='CACHE_TTL',attempts='LLM_ATTEMPTS',deadline='REQUEST_DEADLINE',daily_tokens='DAILY_TOKENS',user_rpm='USER_RPM',concurrency='AI_CONCURRENCY',retrieval_failure='RETRIEVAL_FAILURE',daily_budget='DAILY_BUDGET_USD',input_price='INPUT_PRICE',output_price='OUTPUT_PRICE',provider='LLM_PROVIDER',model='LLM_MODEL',api_key='LLM_API_KEY',base_url='LLM_BASE_URL',timeout='LLM_TIMEOUT_S',delay='MOCK_DELAY_MS',failure='MOCK_FAILURE_KIND',rate='MOCK_FAILURE_RATE',db='DB_PATH',log='LOG_FILE',version='APP_VERSION',token='ACCESS_TOKEN')
        try:
            s=cls(**{k:env[v] for k,v in names.items() if env.get(v) is not None})
            if env.get('DEMO_TOKEN'): s.token=SecretStr(env['DEMO_TOKEN'])
            if env.get('RENDER_GIT_COMMIT'): s.commit=env['RENDER_GIT_COMMIT']
            if env.get('DATA_DIR'): s.db=Path(env['DATA_DIR'])/'campusdesk.sqlite3'
            if s.provider=='groq' and not s.api_key.get_secret_value(): raise RuntimeError('Missing LLM_API_KEY')
            if s.app_env=='production':
                if len(s.token.get_secret_value())<24 or s.token.get_secret_value()=='local-demo-only': raise RuntimeError('Set DEMO_TOKEN (at least 24 characters)')
                if not env.get('DATA_DIR'): raise RuntimeError('Missing DATA_DIR: persistent storage required')
                if not s.cors_origin.startswith('https://') or '*' in s.cors_origin: raise RuntimeError('Set CORS_ORIGIN to HTTPS origin')
                if s.provider=='groq' and s.model!='openai/gpt-oss-20b': raise RuntimeError('Use evaluated LLM_MODEL')
            if not s.token.get_secret_value(): raise ValueError('empty token')
            return s
        except ValueError:
            raise RuntimeError('Некоректна конфігурація .env; перевірте .env.example. ') from None
