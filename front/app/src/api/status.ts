import axios from "axios"

import { UserStatus, StatusUpdate, StatusHandler } from "../types/status"

const host = window.location.host.split(':')[0]
const port = 8003
const API_URL = `http://${host}:${port}`
const WS_URL = `ws://${host}:${port}/ws`

export async function updateStatus(email: string, status: UserStatus) {
  try {
    const response = await axios.post(`${API_URL}/update-user-status?email=${encodeURIComponent(email)}`, 
      { ...status },
      {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
    });

    return { status: true, data: response.data }
  } catch {
    return { status: false, msg: 'Server error' }
  }
}

export function connectUserStatusSocket(initialEmails: string[], handler: StatusHandler) {
  const ws = new WebSocket(`${WS_URL}/user-status`);
  ws.onopen = () => {
    ws.send(JSON.stringify({
        subscribe: Array.from(initialEmails)
    }));
  }
  ws.onerror = e => console.error("WS error", e); 
  ws.onclose = e => console.log("WS closed", e); 
  ws.onmessage = e => {
    try {
      const data: StatusUpdate = JSON.parse(e.data);
      handler(data)
    } catch (e) {
      console.error('Error parsing message:', e);
    }
  };
  return {
    ws,
    addEmail: (email: string) => {
      if (ws.readyState === WebSocket.OPEN)
        ws.send(JSON.stringify({ add: email }));
    }
  };
}