from pydantic import BaseModel
from models_types import * 

class СreateChatRequest(BaseModel):
    email: str
    payload: Chat