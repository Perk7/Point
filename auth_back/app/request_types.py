from pydantic import BaseModel

class EmailRequest(BaseModel):
    email: str

class CodeRequest(BaseModel):
    email: str
    code: str

class AccessTokenRequest(BaseModel):
    email: str

class SendCodeRequest(BaseModel):
    code: str
    email: str

class RegistrationRequest(BaseModel):
    nickname: str
    email: str