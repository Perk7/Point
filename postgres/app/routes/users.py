from typing import Annotated
import os
from urllib.parse import urlparse

import httpx

from fastapi import APIRouter, HTTPException, UploadFile, File, Form

import crud_db.user_crud as user_crud
from cloud_api import CloudApi
from request_types import *

router = APIRouter()
cloud_api = CloudApi()


async def _trigger_planka_resync(emails: list[str]) -> None:
    target_emails = sorted({str(email).strip().lower() for email in (emails or []) if str(email).strip()})
    if not target_emails:
        return

    chats_api_url = (os.getenv("MONGO_API_HOST") or "").strip()
    internal_token = (os.getenv("CHAT_INTERNAL_TOKEN") or "").strip()
    if not chats_api_url or not internal_token:
        return

    parsed = urlparse(chats_api_url)
    if not parsed.scheme:
        chats_api_url = f"http://{chats_api_url}"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(
                f"{chats_api_url.rstrip('/')}/internal/planka/resync-members",
                json={"emails": target_emails},
                headers={"x-chat-internal-token": internal_token},
            )
    except (httpx.RequestError, ValueError):
        # Best effort: user updates and aliases must not fail because of sync transport issues.
        pass

@router.get("/users/email/{email}")
async def get_user_by_email(email: str):
    user = await user_crud.get_user_by_email(email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    result = dict(user)
    if 'token' in result:
        del result['token']
    return result

@router.post("/users/email")
async def get_users_list(request: UsersListRequest):
    users = await user_crud.get_users_list(request.users)
    if not users:
        raise HTTPException(status_code=404, detail="Users not found")
    
    return {'users': users}

@router.get("/users/nickname/{nick}")
async def get_user_by_nickname(nick: str):
    user = await user_crud.get_user_by_username(nick)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    result = dict(user)
    if 'token' in result:
        del result['token']
    return result
    
@router.put('/tokens')
async def add_token(request: TokenRequest):
    success = await user_crud.add_token(request.email, request.token)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to add token")
    return {"message": "Token added successfully"}

@router.post('/tokens/check')
async def check_token(request: TokenRequest):
    exists = await user_crud.check_token(request.email, request.token)
    return {"exists": exists}

@router.post('/tokens/add')
async def swap_token(request: SwapTokenRequest):
    success = await user_crud.swap_token(request.email, request.oldToken, request.newToken)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to swap token")
    return {"message": "Token swapped successfully"}

@router.post('/tokens/remove')
async def remove_token(request: TokenRequest):
    success = await user_crud.remove_token(request.email, request.token)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to remove token")
    return {"message": "Token removed successfully"}

@router.post("/users/")
async def create_user(email: Annotated[str, Form()], username: Annotated[str, Form()], token: Annotated[str, Form()], avatar: UploadFile | None = File(None)):
    if not email or not username:
        raise HTTPException(status_code=400, detail="Email and username are require")
    avatar_url = None
    if avatar: 
        avatar_url = await cloud_api.save_avatar(email, avatar)
        if not avatar_url:
            raise HTTPException(status_code=500, detail="Cloud api error")
        
    is_created = await user_crud.create_user(email, username, avatar_url, token)
    if not is_created:
        raise HTTPException(status_code=500, detail="Creating user error")
    
    return { "status": "success" }

@router.put("/users/")
async def update_user(email: Annotated[str, Form()], clearing_avatar: Annotated[str, Form()], username: Annotated[str, Form()], avatar: UploadFile | None = File(None)):
    update_data = {}
    if not email or not username:
        raise HTTPException(status_code=400, detail="Email and username are require")
    
    update_data["username"] = username
    user = await user_crud.get_user_by_email(email)
    if 'avatar' in user:
        update_data["avatar"] = dict(user)['avatar']
    else: 
        update_data["avatar"] = ''
        
    if avatar and not clearing_avatar:
        saved = await cloud_api.save_avatar(email, avatar)
        if not saved:
            raise HTTPException(status_code=500, detail="Ошибка загрузки аватарки")
        avatar_url = await cloud_api.get_avatar(email)
        update_data["avatar"] = avatar_url
        
    if clearing_avatar:
        await cloud_api.delete_avatar(email)    
        update_data["avatar"] = ''
        
    success = await user_crud.update_user(email, update_data)
    if not success:
        raise HTTPException(status_code=404, detail="User not found")

    await _trigger_planka_resync([email])
    
    return {"message": "User updated successfully"}

@router.delete("/users/{email}")
async def delete_user(email: str):
    await cloud_api.delete_avatar(email)
    success = await user_crud.delete_user(email)
    if not success:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User deleted successfully"}

@router.put("/users/{email}/friends")
async def add_friend_by_email(email: str, friend: FriendData):
    user = await user_crud.get_user_by_email(email)
    if not user:
        raise HTTPException(404, "User not found")
    
    success = await user_crud.remove_friend(email, friend.friend_email)
    if not success:
        raise HTTPException(400, "Failed to edit friend")
    success = await user_crud.add_friend(email, friend.friend_email, friend.friend_nick)
    if not success:
        raise HTTPException(400, "Failed to add friend")

    await _trigger_planka_resync([email])
    
    return {"message": "Friend added successfully"}

@router.delete("/users/{email}/friends/{friend}")
async def remove_friend_by_email(email: str, friend: str):
    user = await user_crud.get_user_by_email(email)
    if not user:
        raise HTTPException(404, "User not found")
    
    success = await user_crud.remove_friend(email, friend)
    if not success:
        raise HTTPException(400, "Failed to remove friend")

    await _trigger_planka_resync([email])
    return {"message": "Friend removed successfully"}

@router.put("/users/{email}/friends/edit")
async def edit_friend_by_email(email: str, friend: FriendData):
    user = await user_crud.get_user_by_email(email)
    if not user:
        raise HTTPException(404, "User not found")
    
    success = await user_crud.remove_friend(email, friend.friend_email)
    if not success:
        raise HTTPException(400, "Failed to edit friend")
    success = await user_crud.add_friend(email, friend.friend_email, friend.friend_nick)
    if not success:
        raise HTTPException(400, "Failed to add friend")

    await _trigger_planka_resync([email])
    
    return {"message": "Friend edited successfully"}

@router.get("/users/{email}/friends")
async def get_friends_by_email(email: str):
    user = await user_crud.get_user_by_email(email)
    if not user:
        raise HTTPException(404, "User not found")
    
    friends = await user_crud.get_friends(email)
    
    return {"friends": friends}

@router.get("/users/search/{pattern}")
async def search_users(pattern: str):
    users = await user_crud.search_user(pattern)
    return {"users": users}

@router.get("/users/similar/{email}")
async def get_suggested_by_email(email: str):
    user = await user_crud.get_user_by_email(email)
    if not user:
        raise HTTPException(404, "User not found")
    
    users = await user_crud.get_similar_users(email)
    return {"users": users}
