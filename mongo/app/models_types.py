from typing import List, Optional
from pydantic import BaseModel, EmailStr, HttpUrl, Field

class Chat(BaseModel):
    members: List[EmailStr]
    name: Optional[str] = None
    avatar: Optional[HttpUrl] = None
    admin: Optional[str] = None
    lastUpdated: Optional[int] = None
    unreadCounts: Optional[dict[str, int]] = None
    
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