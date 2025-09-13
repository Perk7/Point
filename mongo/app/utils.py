import os
from typing import Iterable, List, Any, Dict

import httpx
from dotenv import load_dotenv

load_dotenv()
DB_API = os.getenv('DB_HOST')

def escape_email(email: str) -> str:
    """ Escape an email to be used as a MongoDB key (dots -> colons) """
    return email.replace('.', ':')

def unescape_email(escaped: str) -> str:
    """ Reverse escape applied by ``escape_email`` """
    return escaped.replace(':', '.')

async def fetch_users_info(users: Iterable[str]) -> List[Any]:
    """ Fetch user details from the DB API """
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(f"{DB_API}/users/email", json={'users': list(users)})
            return resp.json().get('users', list(users))
    except Exception:
        # On any network/error return the original list so callers can continue
        return list(users)

def transform_unread_counts(raw: Dict[str, int]) -> Dict[str, int]:
    """ Convert unreadCounts keys from escaped to unescaped emails """
    return {unescape_email(k): v for k, v in raw.items()} if raw else {}