from typing import List, Optional
from pydantic import BaseModel, EmailStr, HttpUrl

class Chat(BaseModel):
    ''' A chat between users '''
    members: List[EmailStr]
    name: Optional[str] = None
    description: Optional[str] = None
    avatar: Optional[HttpUrl] = None
    admin: Optional[str] = None
    lastUpdated: Optional[int] = None
    unreadCounts: Optional[dict[str, int]] = None
    
class Message(BaseModel):
    ''' A message in a chat '''
    time: int
    chatId: int
    sender: EmailStr
    content: Optional[str] = None
    media: Optional[List[HttpUrl]] = None
    read: List[EmailStr] = []
    reply: Optional[int] = None
    changed: bool = False
    resend: Optional[int] = None

class СreateChatRequest(BaseModel):
    ''' A request to create a new chat '''
    email: str
    payload: Chat
    
class EditChatRequest(BaseModel):
    ''' A request to edit an existing chat '''
    email: str
    payload: Chat
    chat_id: str