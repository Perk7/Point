import os
import json
from typing import Dict

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Header, status
from fastapi.middleware.cors import CORSMiddleware
import redis
from pydantic import BaseModel

load_dotenv()
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[ os.getenv('BACK_AUTH_HOST') ],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
)

redis_client = redis.Redis(host='redis', port=6379, db=0)

class CodeData(BaseModel):
    email: str
    data: Dict[str, str|int]

@app.get("/get-code")
def get_code(email: str = Query(..., description="Email")):
    '''
    Получить значение в формате { email: str, value: { code: str, expired: int } }
    \nВ случае неудачи проброс 400-ой или 500-ой ошибки
    '''
    if not email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email hadn't recieved")
    
    key = f"code_{email}"
    value = redis_client.get(key)
    if value is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    try:
        parsed_value = json.loads(value)
    except json.JSONDecodeError:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Server error")
        
    return {"email": email, "value": parsed_value}

@app.post("/set-code")
def set_code(data: CodeData):
    '''
    Установить значение в формате { code: str, expired: int }
    '''
    key = f"code_{data.email}"
    json_value = json.dumps(data.data)
    redis_client.set(key, json_value)
    return {"message": "Success", "email": data.email, "data": data.data}

@app.delete("/delete-code")
def delete_code(email: str = Query(..., description="Email")):
    '''
    Удалить данные о коде подтверждения юзера с email
    '''
    key = f"code_{email}"
    result = redis_client.delete(key)
    if result == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": "Success", "email": email}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv('PORT')))