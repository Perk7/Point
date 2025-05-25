import os
from typing import Optional
from dotenv import load_dotenv
import httpx
from fastapi import HTTPException, status, UploadFile

load_dotenv()

class DatabaseAPI:
    def __init__(self):
        self.host = os.getenv('DB_HOST')
    
    async def _request(self, method: str, endpoint: str, **kwargs):
        url = f"{self.host}{endpoint}"
        async with httpx.AsyncClient() as client:
            try:
                response = await client.request(method, url, **kwargs)
            except (httpx.RequestError, Exception) as e:
                print(f"Request error: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Request failed: {str(e)}"
                )
            
            if response.status_code == 404:
                return {"status": False}
            
            if response.status_code != 200:
                print(f"Error on endpoint {endpoint}: {response.text}")
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Request failed: {response.text}"
                )
            
            result = response.json()
            result['status'] = True
            return result

    async def get_user_by_email(self, email: str):
        endpoint = f"/users/email/{email}"
        return await self._request("GET", endpoint)
    
    async def get_user_by_nickname(self, nickname: str):
        endpoint = f"/users/nickname/{nickname}"
        return await self._request("GET", endpoint)

    async def add_token(self, email: str, token: str):
        endpoint = "/tokens"
        payload = {"email": email, "token": token}
        return await self._request("PUT", endpoint, json=payload)

    async def check_token(self, email: str, token: str):
        endpoint = "/tokens/check"
        payload = {"email": email, "token": token}
        return await self._request("POST", endpoint, json=payload)

    async def swap_token(self, email: str, old_token: str, new_token: str):
        endpoint = "/tokens/add"
        payload = {"email": email, "oldToken": old_token, "newToken": new_token}
        return await self._request("POST", endpoint, json=payload)

    async def remove_token(self, email: str, token: str):
        endpoint = "/tokens/remove"
        payload = {"email": email, "token": token}
        return await self._request("POST", endpoint, json=payload)

    async def create_user(self, email: str, username: str, token: str, avatar: Optional[UploadFile] = None):
        endpoint = "/users/"
        data = {"email": email, "username": username, "token": token}
        files = None
        if avatar:
            content = await avatar.read()
            files = {"avatar": (avatar.filename, content, avatar.content_type)}
        return await self._request("POST", endpoint, data=data, files=files)

    async def update_user(self, email: str, username: str, avatar: Optional[UploadFile] = None, clearing_avatar: bool=False):
        endpoint = f"/users/"
        data = {"email": email, "username": username, "clearing_avatar": clearing_avatar}
        files = None
        if avatar:
            content = await avatar.read()
            files = {"avatar": (avatar.filename, content, avatar.content_type)}
        return await self._request("PUT", endpoint, data=data, files=files)

    async def delete_user(self, email: str):
        endpoint = f"/users/{email}"
        return await self._request("DELETE", endpoint)