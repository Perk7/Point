import axios from "axios"
import { CreatingChat, ChatListHandler, Message, MessagesHandler } from "../types/chats";

const host = window.location.host.split(':')[0]
const API_URL = `http://${host}:8009/api`
const WS_URL =  `ws://${host}:8009/ws`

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

export async function deleteChat(email: string, token: string, chatId: number) {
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
    if (msg.type === 'init') handlers.onInit(msg.chats);
    if (msg.type === 'chat_update') handlers.onUpdate(msg.id, msg.updated);
    if (msg.type === 'chat_delete') handlers.onDelete(msg.id);
  };
  return ws;
}

export function connectChatSocket(email: string, chatId: string, handlers: MessagesHandler) {
  const ws = new WebSocket(`${WS_URL}/chat`);
  ws.onopen = () => ws.send(JSON.stringify({ email, chat_id: chatId }));
  ws.onmessage = e => {
    const msg = JSON.parse(e.data);
    switch(msg.type) {
      case 'init': handlers.onInit(msg.messages); break;
      case 'message_insert': handlers.onAdd(msg.message); break;
      case 'message_update': handlers.onUpdate(msg.message); break;
      case 'message_delete': handlers.onDelete(msg.id); break;
      case 'chat_update': handlers.onChatUpdate(msg.chat); break;
    }
  };
  return {
    ws,
    add: (message: Message) => ws.send(JSON.stringify({ action: 'add', message })),
    update: (message: Message) => ws.send(JSON.stringify({ action: 'update', message, id: message._id })),
    remove: (id: string) => ws.send(JSON.stringify({ action: 'delete', id })),
  };
}