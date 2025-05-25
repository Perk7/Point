import re
import os
from datetime import datetime, timedelta, timezone
from typing import Literal, Optional

import jwt
import secrets
from dotenv import load_dotenv

load_dotenv()
token_type = Literal['access', 'refresh', 'registration']

class AuthLogic:
    def __init__(self):
        self.secret_access_key = os.getenv('SECRET_ACCESS_TOKEN')
        self.secret_registration_key = os.getenv('SECRET_REGISTRATION_TOKEN')
        self.secret_refresh_key = os.getenv('SECRET_REFRESH_TOKEN')
        self.algorithm = "HS256"
    
    def validate_email(self, email: str) -> bool:
        pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,63}$"
        return re.match(pattern, email) is not None

    def generate_code(self) -> str:
        return ''.join(secrets.choice('0123456789') for _ in range(6))

    def verify_code(self, email: str, code: str) -> bool:
        return self.codes.get(email)['code'] == code
    
    def update_token(self, email: str, refresh_token: str) -> Optional[tuple[str]]:
        try:
            refresh_decoded = self.check_token(email, refresh_token, 'refresh')
            if refresh_decoded == 'failed':
                raise jwt.InvalidTokenError
            if refresh_decoded == 'expired':
                raise jwt.ExpiredSignatureError
            
            new_access_token = self.create_token(email, 'access')
            new_refresh_token = self.create_token(email, 'refresh')
            
            return new_access_token, new_refresh_token
        
        except jwt.ExpiredSignatureError:
            print("Refresh-token has expired")
        except jwt.InvalidTokenError:
            print("Invalid token")

    def create_token(self, email: str, type=token_type) -> str:
        timedeltas = {
            'access': timedelta(minutes=15),
            'refresh': timedelta(days=15),
            'registration': timedelta(minutes=30)
        }
        
        to_encode = {
            "sub": email,
            "type": type,
            "exp": datetime.now(timezone.utc) + timedeltas[type]
        }
        
        match type:
            case "access":
                secret_key = self.secret_access_key
            case "registration":
                secret_key = self.secret_registration_key
            case "refresh":
                secret_key = self.secret_refresh_key
            
        return jwt.encode(to_encode, secret_key, algorithm=self.algorithm)

    def check_token(self, email: str, token: str, type=token_type) -> str:
        match type:
            case "access":
                secret_key = self.secret_access_key
            case "registration":
                secret_key = self.secret_registration_key
            case "refresh":
                secret_key = self.secret_refresh_key
        
        try:
            decoded_token = jwt.decode(token, secret_key, algorithms=[self.algorithm])
        except jwt.ExpiredSignatureError:
            return 'expired'
        except Exception:
            return 'failed'
        
        if decoded_token['sub'] != email and decoded_token['type'] != type:
            return 'failed'
        
        return 'success'