import asyncio
from fastapi import FastAPI

from redis_service import get_json_from_redis

async def listen_to_redis_changes(app: FastAPI):
    '''Listen to Redis keyspace notifications and notify WebSocket clients'''
    redis = app.state.redis
    pubsub = redis.pubsub()
    await pubsub.psubscribe("__keyspace@0__:user_status:*")
    try:
        while True:
            message = await pubsub.get_message(ignore_subscribe_messages=True)
            if message:
                channel = message['channel']
                redis_key = channel.split(':', 1)[1]
                if redis_key.startswith('user_status:'):
                    email = redis_key.split(':', 1)[1]
                    data = await get_json_from_redis(redis, redis_key)
                    for connection in app.state.active_connections.copy():
                        if email in connection.subscribed_emails:
                            try:
                                await connection.websocket.send_json({"email": email, "data": data})
                            except Exception as e:
                                app.state.active_connections.remove(connection)
                                print(f"Connection error: {e}")
            await asyncio.sleep(0.01)
    except asyncio.CancelledError:
        await pubsub.unsubscribe()
        await pubsub.close()
        print("Redis pubsub connection closed")