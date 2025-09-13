import os
from typing import Any, Dict, Optional

import httpx
from fastapi import HTTPException, status

class ProxyRequests():
    POSTGRES_API_URL = os.getenv('DB_HOST')
    MONGO_API_URL = os.getenv('MONGO_API_HOST')
    
    @classmethod
    def inject_token(cls, result: Dict[str, Any], token: str) -> Dict[str, Any]:
        """Attach refreshed token to upstream response payload."""
        result['token'] = token
        return result
    
    @classmethod
    async def proxy_get(cls, path: str, detail: str = "Error request") -> Dict[str, Any]:
        """
        Perform a GET request to the configured POSTGRES_API_URL and return JSON or raise HTTPException.

        Args:
            path: Path appended to POSTGRES_API_URL (should start with '/').
            detail: Error detail used when raising an HTTPException on non-200.
        """
        url = f"{ProxyRequests.POSTGRES_API_URL}{path}"
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(url)
        except httpx.RequestError:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=detail)
        if resp.status_code != 200:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)
        return resp.json()

    @classmethod
    async def proxy_put(cls, path: str, json: Optional[dict] = None, detail: str = "Error request") -> Dict[str, Any]:
        """
        Perform a PUT request to POSTGRES_API_URL and return JSON or raise HTTPException.

        Args:
            path: Path appended to POSTGRES_API_URL (should start with '/').
            detail: Error detail used when raising an HTTPException on non-200.
        """
        url = f"{ProxyRequests.POSTGRES_API_URL}{path}"
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.put(url, json=json)
        except httpx.RequestError:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=detail)
        if resp.status_code != 200:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)
        return resp.json()

    @classmethod
    async def proxy_delete(cls, path: str, detail: str = "Error request") -> Dict[str, Any]:
        """Perform a DELETE request to POSTGRES_API_URL and return JSON or raise HTTPException.

        Args:
            path: Path appended to POSTGRES_API_URL (should start with '/').
            detail: Error detail used when raising an HTTPException on non-200.
        """
        url = f"{ProxyRequests.POSTGRES_API_URL}{path}"
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.delete(url)
        except httpx.RequestError:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=detail)
        if resp.status_code != 200:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)
        return resp.json()