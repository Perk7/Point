import os
from typing import Dict, Any

from fastapi import  HTTPException, APIRouter, status, Response, Cookie, Header
import httpx
from dotenv import load_dotenv

from auth_middleware import auth_middleware
from request_types import FriendCD

router = APIRouter()
load_dotenv()

POSTGRES_API_URL = os.getenv('DB_HOST')

@router.get("/friends/{email}")
async def get_user_friends(email: str, response: Response, refresh_token: str|None = Cookie(default=None), authorization: str = Header()) -> Dict[str, Any]:
    token = await auth_middleware(email, response, refresh_token, authorization)
    
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{POSTGRES_API_URL}/users/{email}/friends")
    if resp.status_code != 200:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error friends list")
    
    result = resp.json()
    result['token'] = token
    return result

@router.post("/friends/{email}")
async def add_friend(email: str, friend: FriendCD, response: Response, refresh_token: str|None = Cookie(default=None), authorization: str = Header()) -> Dict[str, Any]:
    token = await auth_middleware(email, response, refresh_token, authorization)
    
    if not friend.friend_email or not friend.friend_nick:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="friend_nick and friend_email are required")
    
    async with httpx.AsyncClient() as client:
        resp = await client.put(f"{POSTGRES_API_URL}/users/{email}/friends", json=friend.model_dump())
    if resp.status_code != 200:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error adding friend")

    result = resp.json()
    result['token'] = token
    return result

@router.delete("/friends/{email}/{friend}")
async def remove_friend(email: str, friend: str, response: Response, refresh_token: str|None = Cookie(default=None), authorization: str = Header()) -> Dict[str, Any]:
    token = await auth_middleware(email, response, refresh_token, authorization)
    
    if not email or not friend:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="friend_nick and friend_email are required")
    
    async with httpx.AsyncClient() as client:
        resp = await client.delete(f"{POSTGRES_API_URL}/users/{email}/friends/{friend}")
    if resp.status_code != 200:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error adding friend")

    result = resp.json()
    result['token'] = token
    return result

@router.post("/friends/{email}/edit")
async def edit_friend(email: str, friend: FriendCD, response: Response, refresh_token: str|None = Cookie(default=None), authorization: str = Header()) -> Dict[str, Any]:
    token = await auth_middleware(email, response, refresh_token, authorization)
    
    if not friend.friend_email or not friend.friend_nick:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="friend_nick and friend_email are required")
    
    async with httpx.AsyncClient() as client:
        resp = await client.put(f"{POSTGRES_API_URL}/users/{email}/friends/edit", json=friend.model_dump())
    if resp.status_code != 200:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error adding friend")

    result = resp.json()
    result['token'] = token
    return result