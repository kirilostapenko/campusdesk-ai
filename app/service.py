from datetime import datetime,timezone
from uuid import uuid4
from app.models import Record,Intake
class Service:
    def __init__(self,storage,orchestration,journal): self.storage=storage; self.orchestration=orchestration; self.journal=journal
    def create(self,body:Intake,owner,rid):
        self.journal.event(rid,'service','create')
        draft=self.orchestration.draft(body.text,rid,owner)
        record=Record(id=uuid4().hex,owner=owner,created_at=datetime.now(timezone.utc).isoformat(),draft=draft)
        self.storage.save(record); self.journal.event(rid,'storage','saved')
        return record
