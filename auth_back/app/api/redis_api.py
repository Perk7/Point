import os
from dotenv import load_dotenv
import httpx

from fastapi import HTTPException, status

load_dotenv()

class RedisAPI:
    """ Wrapper for Redis microservice HTTP endpoints """

    def __init__(self):
        self.host = os.getenv('REDIS_HOST')
    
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
                print(f"Error: Redis {endpoint}")
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Redis request failed: {response.text}"
                )
            
            result = response.json()
            result['status'] = True
            return result
    
    async def get_code(self, email: str):
        return await self._request("GET", "/get-code", params={'email': email})
                
    async def set_code(self, email: str, code: str, expired: int):
        data = {"code": code, "expired": expired}
        return await self._request("POST", "/set-code", json={"email": email, "data": data})
                
    async def delete_code(self, email: str):
        return await self._request("DELETE", "/delete-code", params={'email': email})
    
    async def delete_attempts(self, email: str):
        return await self._request("DELETE", "/attempts", params={'email': email})
    
    async def get_attempts(self, email: str):
        return await self._request("GET", "/attempts", params={'email': email})
    
    async def incr_attempts(self, email: str):
        return await self._request("PUT", "/attempts", json={'email': email})
    
    async def ttl_attempts(self, email: str):
        return await self._request("GET", "/attempts/ttl", params={'email': email})
    
    async def expire_attempts(self, email: str, seconds: int):
        return await self._request("PUT", "/attempts/ttl", json={'email': email, 'sec': seconds})