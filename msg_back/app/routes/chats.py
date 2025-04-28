import os
import asyncio
from typing import List, Dict, Any

from fastapi import  HTTPException, APIRouter, Query, Cookie, Header, WebSocket, WebSocketDisconnect
import httpx
from dotenv import load_dotenv

from auth_middleware import auth_middleware
from request_types import *

router = APIRouter()
load_dotenv()

MONGO_API_URL = os.getenv('MONGO_API_HOST')
POSTGRES_API_URL = os.getenv('DB_HOST')

