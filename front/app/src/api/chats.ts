import axios from "axios"
import { CreatingChat, ChatListHandler, Message, MessagesHandler, UpdatingChat, messageControlType } from "../types/chats";

const host = window.location.host.split(':')[0]
const port = 8009
const API_URL =  `http://${host}:${port}/api`
const WS_URL =  `ws://${host}:${port}/ws`

export async function createChat(email: string, token: string, chat: CreatingChat) {
  try {
    const response = await axios.post(`${API_URL}/chats/`, 
        {
            email: email,
            payload: chat
        }, { 
        headers: { 
            Authorization: `Bearer ${token}`,  
            "Access-Control-Allow-Origin": "*",
        }, 
        withCredentials: true 
    })  

    return { status: true, chat: response.data.chat, token: response.data.token ?? '' }
  } catch {
    return { status: false, msg: 'Server error' }
  }
}

export async function editChat(email: string, token: string, chat: UpdatingChat, avatar: Blob|null=null) {
  const formData = new FormData();
  formData.append('email', email);
  formData.append('chat_id', chat._id||'');
  formData.append('payload', JSON.stringify(chat));
  if (avatar) {
      formData.append('avatar', avatar);
  }

  try {
    const response = await axios.put(`${API_URL}/chats/`, formData,
        { 
        headers: { 
            Authorization: `Bearer ${token}`,  
            "Access-Control-Allow-Origin": "*",
        }, 
        withCredentials: true 
    })  

    return { status: true, chat: response.data.chat, token: response.data.token ?? '' }
  } catch {
    return { status: false, msg: 'Server error' }
  }
}

export async function deleteChat(email: string, token: string, chatId: string) {
  try {
    const response = await axios.delete(`${API_URL}/chats/${email}/${chatId}`, { 
        headers: { 
            Authorization: `Bearer ${token}`,  
            "Access-Control-Allow-Origin": "*",
        }, 
        withCredentials: true 
    })  

    return { status: true, id: response.data.id, token: response.data.token ?? '' }
  } catch {
    return { status: false, msg: 'Server error' }
  }
}

export function connectChatListSocket(email: string, handlers: ChatListHandler) {
  const ws = new WebSocket(`${WS_URL}/chats`);
  ws.onopen = () => ws.send(JSON.stringify({ email }));
  ws.onerror = e => console.error("WS error", e); 
  ws.onclose = e => console.log("WS closed", e); 
  ws.onmessage = e => {
    const msg = JSON.parse(e.data);
    switch(msg.type) {
      case 'init': handlers.onInit(msg.chats); break;
      case 'chat_insert': handlers.onAdd(msg.data); break;
      case 'chat_update': handlers.onUpdate(msg.id, msg.data); break;
      case 'chat_delete': handlers.onDelete(msg.id); break;
      case 'chat_kicked': handlers.onKick(msg.id); break;
    }
  };
  return ws;
}

export function connectChatSocket(email: string, chatId: string, handlers: MessagesHandler): messageControlType {
  const ws = new WebSocket(`${WS_URL}/chat`);
  ws.onopen = () => ws.send(JSON.stringify({ email, chat_id: chatId }));
  ws.onmessage = e => {
    const msg = JSON.parse(e.data);
    switch(msg.type) {
      case 'init': handlers.onInit(msg.messages); break;
      case 'message_insert': handlers.onAdd(msg.message); break;
      case 'message_update': handlers.onUpdate(msg.message); break;
      case 'message_delete': handlers.onDelete(msg.id); break;
      case 'chat_update': handlers.onChatUpdate(msg.data.updated); break;
      case 'previous_messages': handlers.onPreviousMessages(msg.messages); break;
      case 'messages_read': handlers.onReadMessages(msg.email, msg.messages); break;
    }
  };
  return {
    ws,
    add: (message: Message) => ws.send(JSON.stringify({ action: 'add', message })),
    update: (message: Message) => ws.send(JSON.stringify({ action: 'update', message, id: message._id })),
    remove: (id: string) => ws.send(JSON.stringify({ action: 'delete', id })),
    loadPrevious: (oldestMessage: number) => ws.send(JSON.stringify({ action: 'load_previous', oldest_time: oldestMessage })),
    read: (message_ids: string[]) => ws.send(JSON.stringify({ action: 'read', messages: message_ids }))
  };
}