from typing import Any, Dict, Set

from fastapi import WebSocket
from fastapi.websockets import WebSocketDisconnect
from fastapi.encoders import jsonable_encoder
from ws_routes.logger import ws_logger

async def ws_accept_and_get_init(ws: WebSocket) -> Dict[str, Any]:
    """
    Accept a websocket and return the initial JSON message.
    Raises WebSocketDisconnect if receive fails; caller should handle closing.
    """
    try:
        ws_logger.debug("Accepting websocket connection and awaiting init message")
        await ws.accept()
        init = await ws.receive_json()
        ws_logger.debug(f"Received init payload: {init}")
        return init
    except Exception as e:
        ws_logger.error(f"Failed to accept/get init: {e}", exc_info=True)
        raise

def add_connection(mapping: Dict[str, Set[WebSocket]], key: str, ws: WebSocket) -> None:
    """Add connection to mapping"""
    mapping.setdefault(key, set()).add(ws)

def remove_connection(mapping: Dict[str, Set[WebSocket]], key: str, ws: WebSocket) -> None:
    """Safely remove a WebSocket connection and clean up empty sets"""
    if not key:
        return
    conns = mapping.get(key)
    if not conns:
        return
    if ws in conns:
        conns.remove(ws)
    # Clean up empty connection sets to prevent memory leaks
    if len(conns) == 0:
        try:
            del mapping[key]
        except KeyError:
            pass

async def safe_send_json(ws: WebSocket, payload: Any) -> bool:
    """Send JSON to a websocket and safely ignore common connection errors. Returns True if successful."""
    try:
        encoded = jsonable_encoder(payload)
        await ws.send_json(encoded)
        return True
    except WebSocketDisconnect:
        ws_logger.debug("WebSocketDisconnect while sending payload")
        return False
    except RuntimeError as e:
        ws_logger.error(f"RuntimeError while sending payload: {e}")
        return False
    except ConnectionError as e:
        ws_logger.error(f"ConnectionError while sending payload: {e}")
        return False
    except Exception as e:
        ws_logger.error(f"Unexpected error while sending payload: {e}", exc_info=True)
        return False

async def broadcast_conns(conns: Set[WebSocket], payload: Any) -> int:
    """Broadcast payload to a set of websocket connections safely. Returns count of successful sends."""
    if not conns:
        return 0
    
    success_count = 0
    for ws in list(conns):
        if await safe_send_json(ws, payload):
            success_count += 1
    
    return success_count
