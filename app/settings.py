from pathlib import Path
from pydantic import BaseModel, Field, SecretStr
from typing import Literal
from dotenv import dotenv_values
import os
class Settings(BaseModel):
    provider:Literal['mock']='mock'
    model:str='mock-v1'
    api_key:SecretStr=SecretStr('')
    base_url:str='https://api.groq.com/openai/v1'
    timeout:float=Field(default=10,gt=0,le=60)
    delay:int=Field(default=0,ge=0,le=60000)
    failure:Literal['none','timeout','rate_limit','unavailable','invalid_json']='none'
    rate:float=Field(default=0,ge=0,le=1)
    db:Path=Path('state/campusdesk.sqlite3')
    log:Path=Path('logs/app.jsonl')
    version:str='0.14.0'
    token:SecretStr=SecretStr('local-demo-only')
    @classmethod
    def from_env(cls):
        env={**dotenv_values('.env'),**os.environ}
        names=dict(provider='LLM_PROVIDER',model='LLM_MODEL',api_key='LLM_API_KEY',base_url='LLM_BASE_URL',timeout='LLM_TIMEOUT_S',delay='MOCK_DELAY_MS',failure='MOCK_FAILURE_KIND',rate='MOCK_FAILURE_RATE',db='DB_PATH',log='LOG_FILE',version='APP_VERSION',token='ACCESS_TOKEN')
        try:
            s=cls(**{k:env[v] for k,v in names.items() if env.get(v) is not None})
            if not s.token.get_secret_value(): raise ValueError('empty token')
            return s
        except ValueError:
            raise RuntimeError('Некоректна конфігурація .env; перевірте .env.example. ПР14 підтримує лише mock.') from None
