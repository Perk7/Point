from typing import Dict, Set
from pydantic import BaseModel
from fastapi import WebSocket

class TrackedConnection:
    '''Tracked WebSocket connection'''
    def __init__(self, websocket: WebSocket, emails: Set[str] = None):
        self.websocket = websocket
        self.subscribed_emails: Set[str] = emails or set()
        
class CodeData(BaseModel):
    '''Data for authorization code'''
    email: str
    data: Dict[str, str | int]

class IncrAttemptsData(BaseModel):
    '''Data for increasing code input attempts'''
    email: str

class ExpireAttemptsData(BaseModel):
    '''Data for expiring code input attempts'''
    email: str
    sec: int

class UserStatus(BaseModel):
    '''Data for user status'''
    lastVisited: int
    online: bool
    typing: str