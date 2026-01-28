import os
import uvicorn
from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException, status, Header
from pydantic import BaseModel

from mail_handler import send_confirmation_code

load_dotenv()
app = FastAPI()

class SendCodeRequest(BaseModel):
    code: str
    email: str

def check_bearer_token(authorization: str):
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    
    token = authorization.split(' ')[1]
    if token != os.getenv('API_TOKEN'):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer token required"
        )

@app.post("/send-code")
async def send_code(data: SendCodeRequest, authorization: str = Header()):
    '''Send a confirmation code to the specified email address.'''
    check_bearer_token(authorization)
      
    if len(data.code) != 6 or not data.code.isdigit():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Code must be a 6-digit number"
        )
    
    try:
        send_confirmation_code(data.email, data.code)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send email: {str(e)}"
        )
    
    return {"status": "success", "message": "Confirmation code sent"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv('PORT')))