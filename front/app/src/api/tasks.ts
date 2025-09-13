import { TasksHandler, CreatingTask, UpdatingTask, TasksControl } from "../types/tasks";

const host = window.location.host.split(':')[0]
const port = 8000
const WS_URL = `ws://${host}:${port}/ws`

function _connectTasksSocket(type: 'chats'|'users', id: string, handlers: TasksHandler): TasksControl {
  const encodedId = encodeURIComponent(id)
  const ws = new WebSocket(`${WS_URL}/${type}/${encodedId}/tasks`);
  //ws.onopen = () => ws.send(JSON.stringify({ email }));
  ws.onerror = e => console.error(`WS ${type}Task error`, e); 
  ws.onclose = e => console.log(`WS ${type}Task closed`, e); 
  ws.onmessage = e => {
    const msg = JSON.parse(e.data);
    if (msg.operation === 'INITIAL') handlers.onInit(msg.data);
    if (msg.operation == 'INSERT') handlers.onAdd(msg.data);
    if (msg.operation === 'UPDATE') handlers.onUpdate(msg.data);
    if (msg.operation === 'DELETE') handlers.onDelete(msg.data);
  };
  return {
    ws,
    add: (task: CreatingTask) => ws.send(JSON.stringify({ action: 'create', task })),
    update: (task: UpdatingTask) => ws.send(JSON.stringify({ action: 'update', task, id: task.id })),
    remove: (task: UpdatingTask) => ws.send(JSON.stringify({ action: 'delete', task })),
  };
}

export function connectChatTasksSocket(chat_id: string, handlers: TasksHandler): TasksControl {
  return _connectTasksSocket('chats', chat_id, handlers)
}
 
export function connectUserTasksSocket(email: string, handlers: TasksHandler): TasksControl {
  return _connectTasksSocket('users', email, handlers)
}