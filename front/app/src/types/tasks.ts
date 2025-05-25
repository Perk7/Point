import { friendItem } from "./chats";

export type StatusType = 'ToDo'|'In progress'|'Done'|'Backlog';

export interface Task {
    id: string,
    name: string,
    descr?: string,
    progress?: number,
    executors: friendItem[],
    deadline?: number,
    status: StatusType,
    chat_id: string
}

export interface UpdatingTask extends Omit<Task, 'executors'> {
    executors: string[]
}

export interface CreatingTask {
    name: string,
    descr?: string,
    executors: string[],
    progress?: number,
    deadline?: number,
    status: StatusType,
    chat_id: string
}

export interface TasksHandler {
    onInit: (value: Task[]) => void;
    onAdd: (value: Task) => void;
    onUpdate: (value: Task) => void;
    onDelete: (value: Task) => void;
}

export interface TasksControl {
    ws?: WebSocket;
    add: (task: CreatingTask) => void;
    update: (task: UpdatingTask) => void;
    remove: (id: UpdatingTask) => void;
}