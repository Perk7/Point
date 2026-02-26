import os
from typing import Optional

from fastapi import HTTPException, status, Response, Cookie, Header
from dotenv import load_dotenv
import httpx

load_dotenv()
BACK_AUTH_URL = os.getenv('BACK_AUTH_HOST')


async def auth_middleware(
    email: str,
    response: Response,
    refresh_token: Optional[str] = Cookie(default=None),
    authorization: str = Header(),
):
    """
    Verify the user's token with the auth service and forward set-cookie.

    Calls the external auth service at BACK_AUTH_HOST/verify-token. On
    success returns the access token string. On failure an HTTPException is
    raised with an appropriate status code.
    """
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{BACK_AUTH_URL}/verify-token",
                json={"email": email},
                headers={"Authorization": authorization},
                cookies={"refresh_token": refresh_token} if refresh_token else {},
            )
    except httpx.RequestError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Authorization error"
        )

    if resp.status_code != 200:
        try:
            detail = resp.json().get("detail", "Authorization failed")
        except Exception:
            detail = "Authorization failed"
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
        )

    set_cookie = resp.headers.get("set-cookie")
    if set_cookie:
        parts = set_cookie.split(";")
        key_val = parts[0].split("=")
        if len(key_val) >= 2:
            response.set_cookie(
                key=key_val[0], value=key_val[1], httponly=True, max_age=30 * 24 * 60 * 60
            )

    try:
        return resp.json().get("access_token")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authorization service returned invalid response",
        )
