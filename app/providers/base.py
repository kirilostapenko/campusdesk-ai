from typing import Protocol,Iterator
from app.models import ProviderRequest,ProviderResult
class ProviderError(Exception):
    def __init__(self,kind,message,retryable=False,retry_after=0):
        super().__init__(message); self.kind=kind; self.message=message; self.retryable=retryable; self.retry_after=retry_after
class Provider(Protocol):
    def generate(self,request:ProviderRequest)->ProviderResult: ...
    def stream(self,request:ProviderRequest)->Iterator[str]: ...
