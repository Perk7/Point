export type chatItem = {
    username: string,
    message: string,
    isActive: boolean,
    avatar: string
}

export type friendItem = {
    username: string;
    email: string;
    avatar?: string;
}

export type chatListMode = 'search'|'new'|'default'
export type friendToolMode = 'add'|'edit'|'remove'