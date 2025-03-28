import os
from dotenv import load_dotenv
import httpx

from fastapi import HTTPException, status

load_dotenv()

class MailAPI:
    def __init__(self):
        self.api_key = os.getenv('API_TOKEN')
        self.host = os.getenv('MAIL_HOST')
    
    async def send_mail_code(self, email: str, code: str):
        async with httpx.AsyncClient() as client:
            try:
                headers = {"Authorization": f"Bearer {self.api_key}"}
                response = await client.post(self.host+'/send-code', json={"email": email, "code": code}, headers=headers)
            
            except httpx.RequestError as e:
                print(f"Request error: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Failed to send email: {str(e)}"
                )
                
            except Exception as e:
                print(f"Unexpected error: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Unexpected error: {str(e)}"
                )
                
            if response.status_code != 200:
                print(f"Failed to send email: {response.text}")
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Failed to send email: {response.text}"
                )