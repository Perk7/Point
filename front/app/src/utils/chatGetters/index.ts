import { Chat } from "../../types/chats"
import { getMembersRest } from "../Transaction"
import i18n from "../Transaction"

export function getChatName(chat: Chat|undefined, email: string) {
    if (!chat) return ''
    if (chat.name) return chat.name
    if (chat.members[0].email === email)
      return chat.members[1].username

    return chat.members[0].username
}

export function getStatus(chat: Chat|undefined) {
    if (!chat) return ''
    if (chat.members.length > 2 || chat.name) 
      return `${chat.members.length} ${i18n.t(`members${getMembersRest(chat.members.length)}`)}`

    return ''
}

export function getAvatar(chat: Chat|undefined, email: string) {
    if (!chat) return ''
    if (chat.avatar) return chat.name
    if (chat.members[0].email === email)
      return chat.members[1].avatar

    return chat.members[0].avatar
}