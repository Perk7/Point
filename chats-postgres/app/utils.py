import os
from typing import Iterable, List, Any, Dict

import httpx
from dotenv import load_dotenv

load_dotenv()
host = os.getenv('USERS_DB_HOST')
    
async def fetch_users_info(users: Iterable[str]) -> List[Any]:
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.request('POST', f"{host}/users/email", json={'users': list(users)}, timeout=10.0)
            data = resp.json()
            users = data.get('users')
            
            if users:
                return users
            
            return [{'email': e, 'name': None, 'avatar': None} for e in list(users)]
    except Exception as e:
        print(f"Error fetching user info: {e}")
        return [{'email': e, 'name': None, 'avatar': None} for e in list(users)]

def transform_unread_counts(raw: Dict[str, int]) -> Dict[str, int]:
    """ Return unread counts dict as-is (no transformation needed for PostgreSQL) """
    return raw if raw else {}