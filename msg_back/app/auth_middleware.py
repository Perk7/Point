import os
from dotenv import load_dotenv

from fastapi import HTTPException, status, Response, Cookie, Header
import httpx

load_dotenv()
BACK_AUTH_URL = os.getenv('BACK_AUTH_HOST')


async def auth_middleware(
                email: str,
                response: Response,
                refresh_token: str | None = Cookie(default=None),
                authorization: str = Header(),
            ):
    """
    Verify access/refresh tokens with the authentication service.
    Raises HTTPException on upstream failures or invalid tokens.
    """
    if not BACK_AUTH_URL:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Auth service not configured")

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{BACK_AUTH_URL}/verify-token",
                json={"email": email},
                headers={"Authorization": authorization},
                cookies={"refresh_token": refresh_token} if refresh_token else {},
            )
    except httpx.RequestError:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Authorization error")

    if resp.status_code != 200:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=resp.json().get("detail", "Authorization failed"))

    set_cookie = resp.headers.get("set-cookie")
    if set_cookie:
        parts = set_cookie.split(";")
        key_val = parts[0].split("=")
        response.set_cookie(key=key_val[0], value=key_val[1], httponly=True, max_age=30 * 24 * 60 * 60)

    return resp.json().get("access_token")