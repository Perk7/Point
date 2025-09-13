from typing import Any, Dict, Set

from fastapi import WebSocket
from fastapi.websockets import WebSocketDisconnect

async def ws_accept_and_get_init(ws: WebSocket) -> Dict[str, Any]:
    """
    Accept a websocket and return the initial JSON message.
    Raises WebSocketDisconnect if receive fails; caller should handle closing.
    """
    await ws.accept()
    init = await ws.receive_json()
    return init

def add_connection(mapping: Dict[str, Set[WebSocket]], key: str, ws: WebSocket) -> None:
    mapping.setdefault(key, set()).add(ws)

def remove_connection(mapping: Dict[str, Set[WebSocket]], key: str, ws: WebSocket) -> None:
    if not key:
        return
    conns = mapping.get(key)
    if not conns:
        return
    if ws in conns:
        conns.remove(ws)
    if len(conns) == 0:
        try:
            del mapping[key]
        except KeyError:
            pass

async def safe_send_json(ws: WebSocket, payload: Any) -> None:
    """ Send JSON to a websocket and safely ignore common connection errors """
    try:
        await ws.send_json(payload)
    except (WebSocketDisconnect, RuntimeError, ConnectionError):
        return

async def broadcast_conns(conns: Set[WebSocket], payload: Any) -> None:
    """ Broadcast payload to a set of websocket connections safely """
    if not conns:
        return
    for ws in list(conns):
        await safe_send_json(ws, payload)
