from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
class Model(BaseModel):
    model_config=ConfigDict(extra='forbid', str_strip_whitespace=True)
class Intake(Model):
    text: str=Field(min_length=15,max_length=1200)
class Structured(Model):
    category: Literal["unknown","wifi","printer","account","software"]
    summary: str=Field(min_length=1,max_length=200)
    article_ids: list[str]=Field(max_length=3)
    missing_information: list[str]=Field(max_length=5)
class Reference(Model):
    article_id:str
    article_title:str
    steps:list[str]
class Draft(Model):
    category:Literal['unknown','network','wifi','printer','account','software']
    summary:str
    references:list[Reference]
    source:Literal['mock','groq','record','fallback']
    missing_information:list[str]
    needs_human_review:bool=True
    warning:str
class Record(Model):
    id:str
    owner:str
    created_at:str
    status:Literal['draft','confirmed']='draft'
    original_summary:str|None=None
    edited:bool=False
    draft:Draft
class ProviderRequest(Model):
    messages:list[dict[str,str]]
    model:str
    timeout:float
    temperature:float=0
    max_tokens:int=512
    schema_:dict=Field(default_factory=dict)
class ProviderResult(Model):
    text:str
    model:str
    input_tokens:int=Field(ge=0)
    output_tokens:int=Field(ge=0)
class Error(Model):
    kind:str
    message:str
    retryable:bool
    request_id:str
class ErrorEnvelope(Model):
    error:Error

class Edit(Model):
    summary: str=Field(min_length=1,max_length=200)
