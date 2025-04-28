export type friendItem = {
    username: string;
    email: string;
    avatar?: string;
}

export type Chat = {
    _id?: string;
    members: friendItem[];
    name?: string;
    avatar?: string;
    lastUpdated?: Message;
}

export type ChatChanges = {
    _id?: string;
    members?: friendItem[];
    name?: string;
    avatar?: string;
    lastUpdated?: Message;
}

export type CreatingChat = {
    members: string[];
    name?: string;
    avatar?: string;
}

export type Message = {
    _id?: string;
    chatid: string;
    time: number;
    sender: string;
    text?: string;
    media?: string[];
    read: string[];
    reply?: string;
    changed: boolean;
    resend?: string;
}

export type ChatListHandler = {
    onInit: (value: Chat[]) => void;
    onUpdate: (id: string, updated: ChatChanges) => void;
    onDelete: (value: string) => void;
}

export type MessagesHandler = {
    onInit: (value: Message[]) => void;
    onAdd: (value: Message) => void;
    onUpdate: (value: Message) => void;
    onDelete: (value: string) => void;
    onChatUpdate: (value: Chat) => void;
}

export type messageControlType = {
    ws?: WebSocket;
    add: (message: Message) => void;
    update: (message: Message) => void;
    remove: (message_id: string) => void
}

export type chatListMode = 'search'|'new'|'default'
export type friendToolMode = 'add'|'edit'|'remove'