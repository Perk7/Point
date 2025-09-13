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
    admin?: string;
    lastUpdated?: Message;
    unreadCounts?: { [email: string]: number };
    createdAt: number;
}

export type ChatChanges = {
    _id?: string;
    members?: friendItem[];
    name?: string;
    avatar?: string;
    admin?: string;
    lastUpdated?: Message;
    unreadCounts?: { [email: string]: number };
}

export type UpdatingChat = {
    _id?: string;
    members: string[];
    name?: string;
    avatar?: string|null;
    admin?: string;
    lastUpdated?: Message;
    unreadCounts?: { [email: string]: number };
    createdAt?: number;
}

export type CreatingChat = {
    members: string[];
    name?: string;
    avatar?: string;
    admin?: string;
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
    onAdd: (chat: Chat) => void;
    onUpdate: (id: string, updated: {'full': Chat, 'updated': ChatChanges}) => void;
    onDelete: (id: string) => void;
    onKick: (id: string) => void;
}

export type MessagesHandler = {
    onInit: (value: Message[]) => void;
    onAdd: (value: Message) => void;
    onUpdate: (value: Message) => void;
    onDelete: (value: string) => void;
    onChatUpdate: (value: ChatChanges) => void;
    onPreviousMessages: (list: Message[]) => void;
    onReadMessages: (email: string, message_ids: string[]) => void;
}

export type messageControlType = {
    ws?: WebSocket;
    add: (message: Message) => void;
    update: (message: Message) => void;
    remove: (message_id: string) => void;
    loadPrevious: (oldestMsg: number) => void;
    read: (message_ids: string[]) => void;
}

export type chatListMode = 'search'|'new'|'default'
export type friendToolMode = 'add'|'edit'|'remove'