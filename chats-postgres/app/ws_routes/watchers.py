import asyncio
from collections import defaultdict
import json
from fastapi import FastAPI
import httpx

from serializers import transform_postgres_record
from utils import fetch_users_info, transform_unread_counts
from connections import chat_list_connections, chat_conns

from ws_routes.helpers import detect_changed_fields
from ws_routes.ws_utils import safe_send_json, broadcast_conns
from ws_routes.logger import ws_logger, log_broadcast, log_watchdog_error

FLUSH_INTERVAL = 0.05

async def start_watchers(app: FastAPI):
    ''' Start PostgreSQL LISTEN watchers for chats and messages '''
    loop = asyncio.get_event_loop()
    loop.create_task(watch_chats_changes(app))
    loop.create_task(watch_messages_changes(app))

async def watch_chats_changes(app: FastAPI):
    ''' Watch for changes in the chats table and broadcast updates '''
    db = app.state.db
    pool = db.pool
    
    def chats_listener(conn, pid, channel, payload):
        """Listener callback for chats changes"""
        pass
    
    while True:
        try:
            conn = await pool.acquire()
            # Use asyncio.Queue to receive notifications from asyncpg listener callback
            queue: asyncio.Queue = asyncio.Queue()

            def _chats_listener(_conn, pid, channel, payload):
                try:
                    queue.put_nowait(payload)
                except Exception as _e:
                    ws_logger.error(f"Failed to enqueue chats notification: {_e}")

            await conn.add_listener('chats_changes', _chats_listener)
            
            try:
                while True:
                    # Wait for notification payload from queue with timeout to allow loop interruptions
                    try:
                        payload = await asyncio.wait_for(queue.get(), timeout=5.0)
                    except asyncio.TimeoutError:
                        continue
                    if payload:
                        try:
                            change_data = json.loads(payload)
                            op = change_data.get('op')
                            chat_id = change_data.get('id')
                            chat = change_data.get('chat', {})
                            
                            if op == 'DELETE':
                                members = chat.get('members', [])
                                # normalize member emails (members may be list of strings)
                                member_emails = set()
                                for m in members:
                                    if isinstance(m, dict):
                                        member_emails.add(m.get('email'))
                                    else:
                                        member_emails.add(m)
                                for email, conns in list(chat_list_connections.items()):
                                    if email in member_emails:
                                        for ws in list(conns):
                                            await safe_send_json(ws, {"type": "chat_delete", "id": chat_id})
                                continue
                            
                            doc = transform_postgres_record(chat)
                            full_chat = None
                            
                            if op == 'UPDATE':
                                # Get the full chat data
                                full_chat = await db.fetchrow(
                                    "SELECT * FROM chats WHERE id = $1",
                                    chat_id
                                )
                                if not full_chat:
                                    continue
                                
                                doc = transform_postgres_record(full_chat)
                                event_type = 'update'
                                
                            elif op == 'INSERT':
                                event_type = 'insert'
                            else:
                                continue
                            
                            # Enrich with members and unread counts
                            doc['members'] = await fetch_users_info(doc.get('members', []))
                            
                            unread_rows = await db.fetch(
                                "SELECT user_email, count FROM unread_counts WHERE chat_id = $1",
                                chat_id
                            )
                            doc['unreadCounts'] = {row['user_email']: row['count'] for row in unread_rows}
                            
                            # Get last message if exists
                            if doc.get('last_updated_message_id'):
                                msg_row = await db.fetchrow(
                                    "SELECT * FROM messages WHERE id = $1",
                                    doc['last_updated_message_id']
                                )
                                if msg_row:
                                    doc['lastUpdated'] = transform_postgres_record(msg_row)
                            
                            # Broadcast to chat list connections (for chat_insert events)
                            broadcast_count = 0
                            if event_type == 'insert':
                                # doc['members'] is list of user objects with 'email'
                                member_emails = {m.get('email') for m in doc.get('members', []) if isinstance(m, dict)}
                                for email, conns in list(chat_list_connections.items()):
                                    if email in member_emails:
                                        for ws in list(conns):
                                            try:
                                                if await safe_send_json(ws, {"type": "chat_insert", "id": chat_id, "data": doc}):
                                                    broadcast_count += 1
                                            except Exception as e:
                                                ws_logger.error(f"Error broadcasting chat_insert to {email}: {e}")
                            
                            # Broadcast to chat-specific connections (for both insert and update events)
                            for ws in list(chat_conns.get(chat_id, [])):
                                try:
                                    if event_type == 'update':
                                        # For updates, send both full chat data and changed fields
                                        changed = detect_changed_fields(change_data.get('chat', {}), dict(full_chat)) if full_chat else {}
                                        if await safe_send_json(ws, {"type": "chat_update", "id": chat_id, "data": {"full": doc, "updated": changed}}):
                                            broadcast_count += 1
                                    elif event_type == 'insert':
                                        if await safe_send_json(ws, {"type": "chat_insert", "id": chat_id, "data": doc}):
                                            broadcast_count += 1
                                except Exception as e:
                                    ws_logger.error(f"Error broadcasting to chat connection: {e}")
                            
                            # Also broadcast chat updates to chat_list connections
                            if event_type == 'update':
                                member_emails = {m.get('email') for m in doc.get('members', []) if isinstance(m, dict)}
                                for email, conns in list(chat_list_connections.items()):
                                    if email in member_emails:
                                        for ws in list(conns):
                                            try:
                                                changed = detect_changed_fields(change_data.get('chat', {}), dict(full_chat)) if full_chat else {}
                                                if await safe_send_json(ws, {"type": "chat_update", "id": chat_id, "data": {"full": doc, "updated": changed}}):
                                                    broadcast_count += 1
                                            except Exception as e:
                                                ws_logger.error(f"Error broadcasting chat_update to {email}: {e}")
                            
                            log_broadcast(chat_id, f"chat_{event_type}", broadcast_count)
                        except json.JSONDecodeError as e:
                            ws_logger.error(f"Failed to parse notification payload: {e}")
                        except Exception as e:
                            log_watchdog_error('chats', e, "processing notification")
                        
            finally:
                await conn.remove_listener('chats_changes', _chats_listener)
                await pool.release(conn)
        except Exception as e:
            log_watchdog_error('chats_changes', e)
            await asyncio.sleep(5)


async def watch_messages_changes(app: FastAPI):
    ''' Watch for changes in the messages table and broadcast updates '''
    db = app.state.db
    pool = db.pool
    buffer = {}
    flush_task = None
    
    def messages_listener(conn, pid, channel, payload):
        """Listener callback for messages changes"""
        pass
    
    async def flush_buffers():
        ''' Flush buffered read receipts to relevant chat connections '''
        try:
            flushed_count = 0
            for chatid, data in list(buffer.items()):
                if chatid in chat_conns:
                    for ws in list(chat_conns[chatid]):
                        for email, message_ids in list(data.items()):
                            try:
                                if await safe_send_json(ws, {
                                    "type": 'messages_read',
                                    'email': email,
                                    "messages": message_ids
                                }):
                                    flushed_count += 1
                            except Exception as e:
                                ws_logger.error(f"Error flushing read receipt: {e}")
            if flushed_count > 0:
                ws_logger.debug(f"Flushed {flushed_count} read receipts")
            buffer.clear()
        except Exception as e:
            ws_logger.error(f"Error flushing buffers: {e}", exc_info=True)
            buffer.clear()  # Clear on error to prevent memory leak
    
    ws_logger.info("Starting message changes watcher")
    while True:
        try:
            conn = await pool.acquire()
            # Use asyncio.Queue to receive notifications from asyncpg listener callback
            queue: asyncio.Queue = asyncio.Queue()

            def _messages_listener(_conn, pid, channel, payload):
                try:
                    queue.put_nowait(payload)
                except Exception as _e:
                    ws_logger.error(f"Failed to enqueue messages notification: {_e}")

            await conn.add_listener('messages_changes', _messages_listener)
            ws_logger.info("Message changes listener added")

            try:
                while True:
                    try:
                        payload = await asyncio.wait_for(queue.get(), timeout=5.0)
                    except asyncio.TimeoutError:
                        continue
                    if payload:
                        try:
                            change_data = json.loads(payload)
                            op = change_data.get('op')
                            message_id = change_data.get('id')
                            chat_id = change_data.get('chat_id')
                            message = change_data.get('message', {})
                            
                            ws_logger.debug(f"Message change notification: op={op}, msg_id={message_id}, chat_id={chat_id}")
                            
                            if op == 'DELETE':
                                for ws in list(chat_conns.get(chat_id, [])):
                                    if await safe_send_json(ws, {"type": "message_delete", "id": message_id}):
                                        ws_logger.debug(f"Sent message_delete to chat {chat_id}")
                                log_broadcast(chat_id, 'message_delete', 1)
                                continue
                            
                            doc = transform_postgres_record(message)
                            event_type = f"message_{op.lower()}"
                            
                            # For update operations, check if it's a read update
                            if op == 'UPDATE':
                                # Check if this is a read update (read_by changed)
                                msg_row = await db.fetchrow(
                                    "SELECT read_by FROM messages WHERE id = $1",
                                    message_id
                                )
                                if msg_row:
                                    read_by = msg_row.get('read_by', [])
                                    if read_by:
                                        if chat_id not in buffer:
                                            buffer[chat_id] = defaultdict(list)
                                        for user in read_by:
                                            buffer[chat_id][user].append(str(message_id))
                                        
                                        if flush_task:
                                            flush_task.cancel()
                                        flush_task = asyncio.create_task(asyncio.sleep(FLUSH_INTERVAL))
                                        flush_task.add_done_callback(lambda _: asyncio.create_task(flush_buffers()))
                                        ws_logger.debug(f"Buffered read receipt for message {message_id}")
                                        continue
                            
                            # Broadcast to chat connections
                            broadcast_count = 0
                            for ws in chat_conns.get(chat_id, []):
                                try:
                                    if await safe_send_json(ws, {"type": event_type, "message": doc}):
                                        broadcast_count += 1
                                except Exception as e:
                                    ws_logger.error(f"Error broadcasting message to chat: {e}")
                            
                            log_broadcast(chat_id, event_type, broadcast_count)
                        except json.JSONDecodeError as e:
                            ws_logger.error(f"Failed to parse message notification: {e}")
                        except Exception as e:
                            log_watchdog_error('messages', e, "processing notification")
                        
            finally:
                await conn.remove_listener('messages_changes', _messages_listener)
                await pool.release(conn)
        except Exception as e:
            log_watchdog_error('messages_changes', e)
            buffer.clear()  # Clear buffer on error to prevent memory leak
            await asyncio.sleep(5)
        finally:
            # Ensure buffer is cleared on shutdown
            await flush_buffers()

