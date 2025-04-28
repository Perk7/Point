import os
from typing import Optional

from fastapi import HTTPException, status, Response, Cookie, Header
import httpx

BACK_AUTH_URL = os.getenv('BACK_AUTH_HOST')

async def auth_middleware(
            email: str, 
            response: Response, 
            refresh_token: Optional[str] = Cookie(default=None), 
            authorization: str = Header()
        ):
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(f"{BACK_AUTH_URL}/verify-token", 
                                    json={'email': email}, 
                                    headers={"Authorization": authorization},
                                    cookies={'refresh_token': refresh_token} if refresh_token else {}
                                    )
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Authorization error"
        )
    if resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail=resp.json().get("detail", "Ошибка авторизации")
        )
    if "set-cookie" in resp.headers:
        set_cookie = resp.headers["set-cookie"]
        parts = set_cookie.split(";")
        key_val = parts[0].split("=")
        response.set_cookie(
            key=key_val[0],
            value=key_val[1],
            httponly=True,
            max_age=30 * 24 * 60 * 60
        )
        
    return resp.json()['access_token']