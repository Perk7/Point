import re
import os
from datetime import datetime, timedelta, timezone
from typing import Literal, Optional

import jwt
import secrets
from dotenv import load_dotenv

load_dotenv()
TokenType = Literal['access', 'refresh', 'registration']


class AuthLogic:
    """ Authentication helper that creates/verifies JWT tokens and manages simple code generation """

    TIMEDLTAS = {
        'access': timedelta(minutes=15),
        'refresh': timedelta(days=15),
        'registration': timedelta(minutes=30),
    }

    def __init__(self):
        self._secrets = {
            'access': os.getenv('SECRET_ACCESS_TOKEN'),
            'refresh': os.getenv('SECRET_REFRESH_TOKEN'),
            'registration': os.getenv('SECRET_REGISTRATION_TOKEN')
        }
        self.algorithm = "HS256"

    def validate_email(self, email: str) -> bool:
        """ Return True when `email` matches a simple RFC-like pattern """
        pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,63}$"
        return re.match(pattern, email) is not None

    def generate_code(self) -> str:
        return ''.join(secrets.choice('0123456789') for _ in range(6))

    def _secret_for(self, t: TokenType) -> Optional[str]:
        """Return secret value for given token type or None if missing."""
        return self._secrets.get(t)

    def _timedelta_for(self, t: TokenType) -> timedelta:
        return self.TIMEDLTAS[t]

    def update_token(self, email: str, refresh_token: str) -> Optional[tuple[str, str]]:
        """Validate provided refresh token and return a tuple of (new_access, new_refresh).

        On invalid/expired tokens returns None.
        """
        refresh_status = self.check_token(email, refresh_token, 'refresh')
        if refresh_status != 'success':
            # keep the original behavior of mapping errors to None
            return None

        new_access_token = self.create_token(email, 'access')
        new_refresh_token = self.create_token(email, 'refresh')
        return new_access_token, new_refresh_token

    def create_token(self, email: str, t: TokenType = 'access') -> str:
        """Create a JWT for given email and token type."""
        exp = datetime.now(timezone.utc) + self._timedelta_for(t)
        to_encode = {"sub": email, "type": t, "exp": exp}
        secret_key = self._secret_for(t)
        if not secret_key:
            raise RuntimeError(f"Missing secret for token type: {t}")
        return jwt.encode(to_encode, secret_key, algorithm=self.algorithm)

    def check_token(self, email: str, token: str, t: TokenType = 'access') -> str:
        """ Decode `token` using secret for type `t` and validate its subject """
        secret_key = self._secret_for(t)
        if not secret_key:
            return 'failed'

        try:
            decoded_token = jwt.decode(token, secret_key, algorithms=[self.algorithm])
        except jwt.ExpiredSignatureError:
            return 'expired'
        except Exception:
            return 'failed'

        if decoded_token.get('sub') != email or decoded_token.get('type') != t:
            return 'failed'

        return 'success'