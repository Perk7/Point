from typing import List, Optional
from pydantic import BaseModel, EmailStr, HttpUrl, Field

class Chat(BaseModel):
    members: List[EmailStr]
    name: Optional[str] = None
    avatar: Optional[HttpUrl] = None
    lastUpdated: Optional[int] = None
    
class Message(BaseModel):
    time: int
    chatId: int
    sender: EmailStr
    text: Optional[str] = None
    media: Optional[List[HttpUrl]] = []
    read: List[EmailStr]
    reply: Optional[int] = None
    changed: bool
    resend: Optional[int] = None