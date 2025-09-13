from typing import Dict, Set
from fastapi import WebSocket

chat_list_connections: Dict[str, Set[WebSocket]] = {}
chat_conns: Dict[str, Set[WebSocket]] = {}