from app.models import ProviderRequest,ProviderResult
from app.providers.mock import MockProvider
class Gateway:
    def __init__(self,settings,journal):
        self.s=settings; self.journal=journal; self.provider=MockProvider(settings)
    def generate(self,messages,rid):
        self.journal.event(rid,'gateway','generate')
        self.journal.event(rid,'provider','mock')
        return ProviderResult.model_validate(self.provider.generate(ProviderRequest(messages=messages,model=self.s.model,timeout=self.s.timeout)))
