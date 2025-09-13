from typing import Dict, Any

from fastapi import HTTPException, APIRouter, status, Response, Cookie, Header
from dotenv import load_dotenv

from auth_middleware import auth_middleware
from request_types import FriendCD
from routes.utils import ProxyRequests

router = APIRouter()
load_dotenv()

@router.get("/friends/{email}")
async def get_user_friends(
                    email: str,
                    response: Response,
                    refresh_token: str | None = Cookie(default=None),
                    authorization: str = Header(),
                ) -> Dict[str, Any]:
    
    """ Return list of friends for given user """
    token = await auth_middleware(email, response, refresh_token, authorization)
    result = await ProxyRequests.proxy_get(f"/users/{email}/friends", detail="Error friends list")
    return ProxyRequests.inject_token(result, token)

@router.post("/friends/{email}")
async def add_friend(
                    email: str,
                    friend: FriendCD,
                    response: Response,
                    refresh_token: str | None = Cookie(default=None),
                    authorization: str = Header(),
                ) -> Dict[str, Any]:
    
    """ Add a friend record for the provided user. """
    token = await auth_middleware(email, response, refresh_token, authorization)
    if not friend.friend_email or not friend.friend_nick:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="friend_nick and friend_email are required")
    result = await ProxyRequests.proxy_put(f"/users/{email}/friends", json=friend.model_dump(), detail="Error adding friend")
    return ProxyRequests.inject_token(result, token)

@router.delete("/friends/{email}/{friend}")
async def remove_friend(
                    email: str,
                    friend: str,
                    response: Response,
                    refresh_token: str | None = Cookie(default=None),
                    authorization: str = Header(),
                ) -> Dict[str, Any]:
    
    """Remove a friend by nick (or id) from the user's friends list."""
    token = await auth_middleware(email, response, refresh_token, authorization)
    if not email or not friend:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="friend_nick and friend_email are required")
    result = await ProxyRequests.proxy_delete(f"/users/{email}/friends/{friend}", detail="Error removing friend")
    return ProxyRequests.inject_token(result, token)


@router.post("/friends/{email}/edit")
async def edit_friend(
                    email: str,
                    friend: FriendCD,
                    response: Response,
                    refresh_token: str | None = Cookie(default=None),
                    authorization: str = Header(),
                ) -> Dict[str, Any]:
    
    """Edit an existing friend entry for the given user."""
    token = await auth_middleware(email, response, refresh_token, authorization)
    if not friend.friend_email or not friend.friend_nick:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="friend_nick and friend_email are required")
    result = await ProxyRequests.proxy_put(f"/users/{email}/friends/edit", json=friend.model_dump(), detail="Error editing friend")
    return ProxyRequests.inject_token(result, token)