from app.models import ProviderResult
from .base import ProviderError
class GroqProvider:
    def __init__(self,s):
        import openai
        self.sdk=openai
        self.client=openai.OpenAI(api_key=s.api_key.get_secret_value(),base_url=s.base_url,max_retries=0)
    def generate(self,r):
        o=self.sdk
        try:
            a=self.client.chat.completions.create(model=r.model,messages=r.messages,temperature=r.temperature,max_completion_tokens=r.max_tokens,timeout=r.timeout,response_format={'type':'json_schema','json_schema':{'name':'triage','strict':True,'schema':r.schema_}})
            return ProviderResult(text=a.choices[0].message.content or '',model=a.model,input_tokens=a.usage.prompt_tokens,output_tokens=a.usage.completion_tokens)
        except o.APITimeoutError: raise ProviderError('timeout','Час очікування вичерпано.',True) from None
        except o.RateLimitError as e:
            try: wait=max(0,float(e.response.headers.get('Retry-After',0)))
            except ValueError: wait=0
            raise ProviderError('rate_limit','Ліміт провайдера.',True,wait) from None
        except (o.APIConnectionError,o.InternalServerError): raise ProviderError('unavailable','Провайдер недоступний.',True) from None
        except o.AuthenticationError: raise ProviderError('auth','Помилка автентифікації провайдера.') from None
        except o.BadRequestError as e:
            code=getattr(e,'code',None)
            if code in ('json_validate_failed','json_schema_validation_failed'):
                raise ProviderError('invalid_output','Провайдер не зміг сформувати JSON.') from None
            safe_code=code if code in ('invalid_request_error','context_length_exceeded','model_not_found') else 'other'
            raise ProviderError('bad_request',f'Провайдер відхилив запит ({safe_code}).') from None
        except o.APIError: raise ProviderError('bad_request','Провайдер відхилив запит.') from None
    def stream(self,r): yield self.generate(r).text
