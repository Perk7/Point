import asyncio
from collections import defaultdict

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import FastAPI
import httpx

from serializers import transform_mongo_doc
from utils import fetch_users_info, transform_unread_counts
from connections import chat_list_connections, chat_conns

from ws_routes.helpers import detect_changed_fields

FLUSH_INTERVAL = 0.05

async def start_watchers(app: FastAPI):
    ''' Start MongoDB change stream watchers for chats and messages '''
    loop = asyncio.get_event_loop()
    loop.create_task(watch_chats_changes(app))
    loop.create_task(watch_messages_changes(app))

async def watch_chats_changes(app: FastAPI):
    ''' Watch for changes in the chats collection and broadcast updates '''
    chats_collection = app.state.chats_collection
    async with chats_collection.watch([], full_document="updateLookup", full_document_before_change="whenAvailable") as stream:
        try:
            async for change in stream:
                op = change.get('operationType')

                if op == "delete":
                    pre = change.get("fullDocumentBeforeChange")
                    if pre:
                        chat_id = str(pre.get("id") or change["documentKey"]["_id"])
                        for email, conns in list(chat_list_connections.items()):
                            if email in pre.get("members", []):
                                for ws in list(conns):
                                    try:
                                        await ws.send_json({"type": "chat_delete", "id": chat_id})
                                    except RuntimeError:
                                        continue
                    continue

                full = change.get('fullDocument')
                if not full:
                    continue

                doc = transform_mongo_doc(full)
                chat_id = doc.get("_id")

                if op == "update":
                    before = change.get("fullDocumentBeforeChange")
                    after = change.get("fullDocument")
                    if before and after:
                        changed_fields = transform_mongo_doc(detect_changed_fields(before, after))
                        after = transform_mongo_doc(after)
                    else:
                        continue

                    if 'members' in changed_fields and before.get('members'):
                        after_members_set = set(changed_fields['members'])
                        removed_members = [m for m in before.get('members') if m not in after_members_set]

                        # notify removed members and delete related tasks
                        for member in removed_members:
                            if member in chat_list_connections:
                                for ws in list(chat_list_connections[member]):
                                    try:
                                        await ws.send_json({"type": "chat_kicked", "id": chat_id})
                                    except RuntimeError:
                                        continue

                        for member in removed_members:
                            try:
                                async with httpx.AsyncClient() as client:
                                    await client.delete(f"{app.state.db_api}/tasks/{chat_id}/{member}")
                            except Exception as e:
                                print(f"Error deleting tasks for {member}: {str(e)}")

                        changed_fields['members'] = await fetch_users_info(changed_fields['members'])

                    if 'lastUpdated' in changed_fields and changed_fields['lastUpdated']:
                        message = await app.state.messages_collection.find_one({"_id": ObjectId(changed_fields['lastUpdated'])})
                        if message:
                            changed_fields['lastUpdated'] = transform_mongo_doc(message)

                    if 'members' in after:
                        after['members'] = await fetch_users_info(after['members'])

                    if 'lastUpdated' in after and after['lastUpdated']:
                        message = await app.state.messages_collection.find_one({"_id": ObjectId(after['lastUpdated'])})
                        if message:
                            after['lastUpdated'] = transform_mongo_doc(message)

                    after['unreadCounts'] = transform_unread_counts(after.get('unreadCounts'))
                    result = {'full': after, 'updated': changed_fields}
                    event_type = 'update'

                elif op == 'insert':
                    event_type = 'insert'
                    result = doc
                    if 'members' in result:
                        result['members'] = await fetch_users_info(result['members'])
                    if 'lastUpdated' in result and result['lastUpdated']:
                        message = await app.state.messages_collection.find_one({"_id": ObjectId(result['lastUpdated'])})
                        if message:
                            result['lastUpdated'] = transform_mongo_doc(message)
                    result['unreadCounts'] = transform_unread_counts(result.get('unreadCounts'))

                # broadcast
                for email, conns in list(chat_list_connections.items()):
                    if email in doc.get('members', []):
                        for ws in list(conns):
                            try:
                                await ws.send_json({"type": f"chat_{event_type}", "id": chat_id, "data": result})
                            except RuntimeError:
                                continue

                for ws in list(chat_conns.get(chat_id, [])):
                    try:
                        await ws.send_json({"type": f"chat_{event_type}", "id": chat_id, "data": result})
                    except RuntimeError:
                        continue

        except (InvalidId, Exception) as e:
            print(f"watch_chats_changes error: {e}")


async def watch_messages_changes(app: FastAPI):
    ''' Watch for changes in the messages collection and broadcast updates '''
    messages_collection = app.state.messages_collection
    buffer = {}
    flush_task = None

    async def flush_buffers():
        ''' Flush buffered read receipts to relevant chat connections '''
        for chatid, data in list(buffer.items()):
            if chatid in chat_conns:
                for ws in list(chat_conns[chatid]):
                    for email, message_ids in list(data.items()):
                        try:
                            await ws.send_json({
                                "type": 'messages_read',
                                'email': email,
                                "messages": message_ids
                            })
                        except Exception:
                            pass
        buffer.clear()

    async with messages_collection.watch([], full_document="updateLookup", full_document_before_change="whenAvailable") as stream:
        try:
            async for change in stream:
                op = change.get('operationType')
                pre = change.get('fullDocumentBeforeChange')
                full = change.get('fullDocument')

                if op == "delete":
                    if pre:
                        chatid = pre.get("chatid")
                        msg_id = str(pre.get("id") or change["documentKey"]["_id"])
                        for ws in list(chat_conns.get(chatid, [])):
                            try:
                                await ws.send_json({"type": "message_delete", "id": msg_id})
                            except RuntimeError:
                                continue
                    continue

                if not full:
                    continue

                doc = transform_mongo_doc(full)
                chatid = doc.get('chatid')
                event_type = f"message_{op}"

                if op == "update":
                    changes = detect_changed_fields(pre, full)
                    if 'read' in changes:
                        if chatid not in buffer:
                            buffer[chatid] = defaultdict(list)
                        for user in doc.get('read', []):
                            buffer[chatid][user].append(str(doc['_id']))

                        if flush_task:
                            flush_task.cancel()
                        flush_task = asyncio.create_task(asyncio.sleep(FLUSH_INTERVAL))
                        flush_task.add_done_callback(lambda _: asyncio.create_task(flush_buffers()))

                        continue

                for ws in chat_conns.get(chatid, []):
                    try:
                        await ws.send_json({"type": event_type, "message": doc})
                    except RuntimeError:
                        continue

        except Exception as e:
            await flush_buffers()
            print(f"watch_messages_changes error: {e}")
        finally:
            await flush_buffers()