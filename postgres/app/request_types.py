from pydantic import BaseModel

class UserCreate(BaseModel):
    email: str
    username: str
    token: str | None = None

class UserUpdate(BaseModel):
    username: str
    
class TokenRequest(BaseModel):
    email: str
    token: str

class SwapTokenRequest(BaseModel):
    email: str
    oldToken: str
    newToken: str
    
class FriendData(BaseModel):
    friend_email: str
    friend_nick: str
    
class UsersListRequest(BaseModel):
    users: list[str]