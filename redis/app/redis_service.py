import json

from dotenv import load_dotenv
load_dotenv()

def get_redis_key(prefix: str, email: str) -> str:
    '''Get Redis key for user status'''
    return f"{prefix}:{email}"

async def get_json_from_redis(redis, key: str):
    '''Get JSON data from Redis by key'''
    value = await redis.get(key)
    if not value:
        return None
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return None