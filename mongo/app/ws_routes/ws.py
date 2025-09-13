from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pymongo import DESCENDING
from bson import ObjectId
from bson.errors import InvalidId

from serializers import transform_mongo_doc
from utils import fetch_users_info, transform_unread_counts, escape_email
from connections import chat_list_connections, chat_conns

from ws_routes.ws_utils import ws_accept_and_get_init, add_connection, remove_connection, safe_send_json
from ws_routes.helpers import generate_safe_decrement_pipeline

ws_router = APIRouter()

MESSAGE_PAGE_LIMIT = 100

@ws_router.websocket('/chats')
async def ws_chats(ws: WebSocket):
    ''' WebSocket endpoint for managing chat list connections and sending initial chat data '''
    chats_collection = ws.app.state.chats_collection
    email = ''
    try:
        init = await ws_accept_and_get_init(ws)
        email = init.get('email')
        if not email:
            await ws.close(code=1008)
            return

        add_connection(chat_list_connections, email, ws)

        cursor = chats_collection.find({"members": email})
        chats = await cursor.to_list(length=None)
        chats = [transform_mongo_doc(chat) for chat in chats]
        for i in chats:
            i['members'] = await fetch_users_info(i.get('members', []))

            if ('lastUpdated' in i and i['lastUpdated']):
                message = await ws.app.state.messages_collection.find_one({"_id": ObjectId(i['lastUpdated'])})
                if message:
                    i['lastUpdated'] = transform_mongo_doc(message)

            i['unreadCounts'] = transform_unread_counts(i.get('unreadCounts'))

        await safe_send_json(ws, {"type": "init", "chats": chats})

        while True:
            await ws.receive_text()

    except WebSocketDisconnect:
        remove_connection(chat_list_connections, email, ws)
    except Exception as e:
        print(f"ws_chats error: {e}")


@ws_router.websocket('/chat')
async def ws_chat(ws: WebSocket):
    ''' WebSocket endpoint for managing individual chat connections and messages '''
    messages_collection = ws.app.state.messages_collection
    chats_collection = ws.app.state.chats_collection
    chat_id = ''
    email = ''
    try:
        init = await ws_accept_and_get_init(ws)
        email = init.get('email')
        chat_id = init.get('chat_id')
        if not email or chat_id is None:
            await ws.close(code=1008)
            return

        add_connection(chat_conns, chat_id, ws)

        cursor = messages_collection.find({"chatid": chat_id}).sort("time", DESCENDING).limit(MESSAGE_PAGE_LIMIT)
        msgs = await cursor.to_list(length=MESSAGE_PAGE_LIMIT)
        msgs = [transform_mongo_doc(chat) for chat in msgs]

        msgs.reverse()
        await safe_send_json(ws, {"type": "init", "messages": msgs})

        while True:
            data = await ws.receive_json()
            action = data.get('action')
            if action == 'load_previous':
                oldest_time = data.get('oldest_time')
                if not oldest_time:
                    await safe_send_json(ws, {"type": "error", "message": "Missing oldest_time"})
                    continue

                cursor = messages_collection.find({
                    "chatid": chat_id,
                    "time": {"$lt": oldest_time}
                }).sort("time", DESCENDING).limit(MESSAGE_PAGE_LIMIT)
                previous_msgs = await cursor.to_list(length=MESSAGE_PAGE_LIMIT)
                previous_msgs.reverse()
                transformed_previous = [transform_mongo_doc(msg) for msg in previous_msgs]

                await safe_send_json(ws, {"type": "previous_messages", "messages": transformed_previous})

            elif action == 'add':
                msg = data.get('message')
                _id = await messages_collection.insert_one(msg)

                chat = await chats_collection.find_one({"_id": ObjectId(chat_id)})
                members = chat.get('members', [])
                sender = msg.get('sender')
                inc_updates = {f"unreadCounts.{escape_email(member)}": 1 for member in members if member != sender}

                await chats_collection.update_one({"_id": ObjectId(chat_id)}, {"$set": {"lastUpdated": _id.inserted_id}, "$inc": inc_updates})

            elif action == 'update':
                msg = data.get('message')
                mid = msg.get('id')
                await messages_collection.update_one({"_id": ObjectId(mid)}, {"$set": msg})

            elif action == 'delete':
                mid = data.get('id')
                object_mid = ObjectId(mid)

                message = await messages_collection.find_one({"_id": object_mid})
                if not message:
                    continue

                chat_id = message['chatid']
                chat = await chats_collection.find_one({"_id": ObjectId(chat_id)})
                if not chat:
                    continue

                sender = message.get('sender', '')
                members = chat.get('members', [])
                read_users = set(message.get('read', []))
                unread_members = [m for m in members if m not in read_users and m != sender]

                if unread_members:
                    pipeline = generate_safe_decrement_pipeline(unread_members, 1)
                    await chats_collection.update_one({"_id": ObjectId(chat_id)}, pipeline)

                delete_result = await messages_collection.delete_one({"_id": object_mid})
                if delete_result.deleted_count > 0:

                    chat = await chats_collection.find_one({"_id": ObjectId(chat_id)})
                    if chat and chat.get('lastUpdated') == object_mid:
                        previous_message = await messages_collection.find_one({
                            "chatid": chat_id, "_id": {"$ne": object_mid}
                        }, sort=[("time", DESCENDING)])
                        new_last_updated = previous_message["_id"] if previous_message else None

                        await chats_collection.update_one({"_id": ObjectId(chat_id)}, {"$set": {"lastUpdated": new_last_updated}})

            elif action == 'read':
                message_ids = data.get('messages', [])
                if not isinstance(message_ids, list):
                    await safe_send_json(ws, {"type": "error", "message": "messageIds must be a list"})
                    continue

                message_oids = [ObjectId(mid) for mid in message_ids]
                result = await messages_collection.update_many({"_id": {"$in": message_oids}, "read": {"$nin": [email]}} , {"$addToSet": {"read": email}})
                count = result.modified_count
                if count > 0:
                    pipeline = generate_safe_decrement_pipeline([email], count)
                    await chats_collection.update_one({"_id": ObjectId(chat_id)}, pipeline)

    except InvalidId as e:
        print(e)
    except WebSocketDisconnect:
        remove_connection(chat_conns, chat_id, ws)
    except Exception as e:
        print(f"ws_chat error: {e}")