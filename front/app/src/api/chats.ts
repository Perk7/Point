import axios from "axios"

const host = window.location.host.split(':')[0]
const API_URL = `http://${host}:8007`
const WS_URL =  `ws://${host}:8007/ws/`

export async function chatListWS(chatListSocket: WebSocket, listener: (data: object) => void) {
    if (chatListSocket) chatListSocket.close();

    chatListSocket = new WebSocket(WS_URL + '?email=${encodeURIComponent(email)}');
    chatListSocket.onmessage = (event) => {
      const updatedChats = JSON.parse(event.data);
      listener(updatedChats);
    };
}