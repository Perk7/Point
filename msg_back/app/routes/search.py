import os
from typing import Dict, Any

from fastapi import  HTTPException, APIRouter, status, Response, Cookie, Header
import httpx
from dotenv import load_dotenv

from auth_middleware import auth_middleware

router = APIRouter()
load_dotenv()

POSTGRES_API_URL = os.getenv('DB_HOST')

@router.get("/search/{email}/{pattern}")
async def search_user(email: str, pattern: str, response: Response, refresh_token: str|None = Cookie(default=None), authorization: str = Header()) -> Dict[str, Any]:
    token = await auth_middleware(email, response, refresh_token, authorization)
    
    if len(pattern) < 3:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="pattern must by longer than 2 symbols")
    
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{POSTGRES_API_URL}/users/search/{pattern}")
    if resp.status_code != 200:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error searching users")

    result = resp.json()
    result['token'] = token
    return result

@router.get("/similar/{email}")
async def get_similar_friends(email: str, response: Response, refresh_token: str|None = Cookie(default=None), authorization: str = Header()) -> Dict[str, Any]:
    token = await auth_middleware(email, response, refresh_token, authorization)
    
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{POSTGRES_API_URL}/users/similar/{email}")
    if resp.status_code != 200:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error request similar users")

    result = resp.json()
    result['token'] = token
    return result