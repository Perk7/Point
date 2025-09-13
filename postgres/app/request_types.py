from pydantic import BaseModel

class UserCreate(BaseModel):
    '''Request model for creating a new user'''
    email: str
    username: str
    token: str | None = None

class UserUpdate(BaseModel):
    '''Request model for updating an existing user'''
    username: str
    
class TokenRequest(BaseModel):
    '''Request model for token operations'''
    email: str
    token: str

class SwapTokenRequest(BaseModel):
    '''Request model for swapping user tokens'''
    email: str
    oldToken: str
    newToken: str
    
class FriendData(BaseModel):
    '''Request model for friend data'''
    friend_email: str
    friend_nick: str
    
class UsersListRequest(BaseModel):
    '''Request model for listing users'''
    users: list[str]