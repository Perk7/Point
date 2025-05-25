import { friendItem } from "../../types/chats";

export function getValidFriendName(email: string, nick: string, friends: friendItem[]) {
    return friends.find(user => user.email === email)?.username || nick
}