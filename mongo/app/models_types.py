from typing import List, Optional
from pydantic import BaseModel, EmailStr, HttpUrl, Field

class Chat(BaseModel):
    id: int
    members: List[EmailStr]

class Message(BaseModel):
    id: int
    chatid: int
    time: int
    sender: EmailStr
    text: Optional[str] = None
    media: Optional[List[HttpUrl]] = []
    status: str = Field(..., pattern="^(sending|sent|read|error)$")
    reply: Optional[int] = None
    changed: bool
    resend: Optional[int] = None