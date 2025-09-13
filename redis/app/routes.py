import json
from fastapi import APIRouter, HTTPException, Query, Request

from models import CodeData, IncrAttemptsData, ExpireAttemptsData, UserStatus
from redis_service import get_redis_key, get_json_from_redis

router = APIRouter()

# --- User status ---

@router.post("/update-user-status")
async def update_user_status(email: str, status: UserStatus, request: Request):
    '''Update user status in Redis (typing/online/lastVisited)'''
    key = get_redis_key("user_status", email)
    value = json.dumps(status.model_dump())
    await request.app.state.redis.set(key, value)
    return {"message": "Status updated", "email": email}

# --- Authorization codes --- 
 
@router.get("/get-code")
async def get_code(request: Request, email: str = Query(..., description="Email")):
    '''Get authorization code by email'''
    if not email:
        raise HTTPException(status_code=400, detail="Email required")
    key = get_redis_key("code", email)
    data = await get_json_from_redis(request.app.state.redis, key)
    if data is None:
        raise HTTPException(status_code=404, detail="Code not found")
    return {"email": email, "value": data}

@router.post("/set-code")
async def set_code(data: CodeData, request: Request):
    '''Set authorization code for email'''
    key = get_redis_key("code", data.email)
    await request.app.state.redis.set(key, json.dumps(data.data))
    return {"message": "Code set", "email": data.email}

@router.delete("/delete-code")
async def delete_code(request: Request, email: str = Query(..., description="Email")):
    '''Delete authorization code by email'''
    key = get_redis_key("code", email)
    deleted = await request.app.state.redis.delete(key)
    if not deleted:
        raise HTTPException(status_code=404, detail="Code not found")
    return {"message": "Code deleted", "email": email}

# --- Code input attempts quantity ---

@router.get("/attempts")
async def get_attempts(request: Request, email: str = Query(..., description="Email")):
    '''Get number of code input attempts by email'''
    if not email:
        raise HTTPException(status_code=400, detail="Email required")
    key = get_redis_key("code_attempts", email)
    data = await get_json_from_redis(request.app.state.redis, key)
    if data is None:
        raise HTTPException(status_code=404, detail="Attempts not found")
    return {"email": email, "value": data}

@router.put("/attempts")
async def incr_attempts(data: IncrAttemptsData, request: Request):
    '''Increase code input attempts by email'''
    key = get_redis_key("code_attempts", data.email)
    await request.app.state.redis.incr(key)
    value = await get_json_from_redis(request.app.state.redis, key)
    if value is None:
        raise HTTPException(status_code=500, detail="Invalid data format")
    return {"message": "Attempts incremented", "email": data.email, 'value': value}

@router.delete("/attempts")
async def delete_attempts(request: Request, email: str = Query(..., description="Email")):
    '''Delete number of code input attempts by email'''
    key = get_redis_key("code_attempts", email)
    deleted = await request.app.state.redis.delete(key)
    if not deleted:
        raise HTTPException(status_code=404, detail="Attempts not found")
    return {"message": "Attempts cleared", "email": email}

# --- Attempts code input TTL ---

@router.get("/attempts/ttl")
async def get_attempts_ttl(request: Request, email: str = Query(..., description="Email")):
    '''Get time-to-live (TTL) for code input attempts by email'''
    if not email:
        raise HTTPException(status_code=400, detail="Email required")
    key = get_redis_key("code_attempts", email)
    value = await request.app.state.redis.ttl(key)
    if value is None or value < 0:
        raise HTTPException(status_code=404, detail="Attempts not found")
    return {"email": email, "value": value}

@router.put("/attempts/ttl")
async def set_attempts_ttl(data: ExpireAttemptsData, request: Request):
    '''Set time-to-live (TTL) for code input attempts by email'''
    key = get_redis_key("code_attempts", data.email)
    await request.app.state.redis.expire(key, data.sec)
    return {"message": "Attempts expiring set.", "email": data.email}