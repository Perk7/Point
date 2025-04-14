from pydantic import BaseModel

class FriendCD(BaseModel):
    friend_email: str
    friend_nick: str