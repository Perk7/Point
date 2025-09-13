from pydantic import BaseModel

class FriendCD(BaseModel):
    """
    Model for creating / editing friend entries.
    """
    friend_email: str
    friend_nick: str