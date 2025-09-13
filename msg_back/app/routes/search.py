from typing import Dict, Any

from fastapi import HTTPException, APIRouter, status, Response, Cookie, Header
from dotenv import load_dotenv

from auth_middleware import auth_middleware
from routes.utils import ProxyRequests

router = APIRouter()
load_dotenv()

@router.get("/search/{email}/{pattern}")
async def search_user(
                    email: str,
                    pattern: str,
                    response: Response,
                    refresh_token: str | None = Cookie(default=None),
                    authorization: str = Header(),
                ) -> Dict[str, Any]:
    
    """
    Search users whose nickname or email contains `pattern`.
    Pattern must be at least 3 characters long.
    """
    token = await auth_middleware(email, response, refresh_token, authorization)
    if len(pattern) < 3:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="pattern must by longer than 2 symbols")
    result = await ProxyRequests.proxy_get(f"/users/search/{pattern}", detail="Error searching users")
    return ProxyRequests.inject_token(result, token)

@router.get("/similar/{email}")
async def get_similar_friends(
                        email: str,
                        response: Response,
                        refresh_token: str | None = Cookie(default=None),
                        authorization: str = Header(),
                    ) -> Dict[str, Any]:
    
    """Return users similar to the provided user's friends (server-side heuristic)."""
    token = await auth_middleware(email, response, refresh_token, authorization)
    result = await ProxyRequests.proxy_get(f"/users/similar/{email}", detail="Error requesting similar users")
    return ProxyRequests.inject_token(result, token)