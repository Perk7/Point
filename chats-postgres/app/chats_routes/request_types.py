from typing import List, Optional
from pydantic import BaseModel, EmailStr, HttpUrl, Field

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
    chatId: str
    sender: EmailStr
    content: Optional[str] = None
    media: Optional[List[HttpUrl]] = None
    read: List[EmailStr] = Field(default_factory=list)
    reply: Optional[int] = None
    changed: bool = False
    resend: Optional[int] = None

class CreateChatRequest(BaseModel):
    ''' A request to create a new chat '''
    email: EmailStr
    payload: Chat
    
class EditChatRequest(BaseModel):
    ''' A request to edit an existing chat '''
    email: EmailStr
    payload: Chat
    chat_id: str


class LeaveChatRequest(BaseModel):
    ''' A request to leave a chat '''
    email: EmailStr
