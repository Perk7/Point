import json
from fastapi import WebSocket, status, WebSocketDisconnect

from models import TrackedConnection
from redis_service import get_redis_key, get_json_from_redis

async def websocket_user_status_handler(websocket: WebSocket):
    '''Handle WebSocket for user status updates'''
    await websocket.accept()
    redis = websocket.app.state.redis
    try:
        initial_data = await websocket.receive_text()
        subscription_data = json.loads(initial_data)
        emails = set(subscription_data.get('subscribe', []))
    except (json.JSONDecodeError, KeyError):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    connection = TrackedConnection(websocket)
    connection.subscribed_emails = emails
    websocket.app.state.active_connections.append(connection)

    async def send_status(email):
        key = get_redis_key("user_status", email)
        status_data = await get_json_from_redis(redis, key)
        if status_data:
            await websocket.send_json({"email": email, "data": status_data})

    for email in emails:
        await send_status(email)

    try:
        while True:
            message = await websocket.receive_text()
            try:
                data = json.loads(message)
                if 'add' in data and isinstance(data['add'], str):
                    new_email = data['add'].lower()
                    connection.subscribed_emails.add(new_email)
                    await send_status(new_email)
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        websocket.app.state.active_connections.remove(connection)