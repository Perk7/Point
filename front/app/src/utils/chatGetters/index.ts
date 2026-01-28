import { Chat, friendItem } from "../../types/chats"
import { UserStatus } from "../../types/status"
import { getValidFriendName } from "../friendsCheck"
import { getMembersRest } from "../translation"
import i18n from "../translation"

import defaultAvatar from '../../assets/images/default_avatar.svg'


export function getChatName(chat: Chat|undefined, email: string, friends?: friendItem[]) {
    if (!chat) return ''
    if (chat.name) return chat.name

    const index = chat.members[0].email === email ? 1 : 0
    
    if (friends)
      return getValidFriendName(chat.members[index].email, chat.members[index].username, friends)
    return chat.members[index].username
}

export function getStatus(chat: Chat|undefined, email: string, statuses: {[email: string]: UserStatus}) {
    if (!chat) return ''
    if (chat.members.length > 2 || chat.name) 
      return `${chat.members.length} ${i18n.t(`members${getMembersRest(chat.members.length)}`)}`

    let myEmail
    if (chat.members[0].email === email)
      myEmail = chat.members[1].email
    else
      myEmail = chat.members[0].email

    if (Object.keys(statuses).includes(myEmail)) {
      const statusTime = new Date(statuses[myEmail].lastVisited)
      const formatOptions: Intl.DateTimeFormatOptions = statusTime.getDay() === new Date(Date.now()).getDay() 
          ? { hour: "numeric", minute: "numeric" }
          : statusTime.getFullYear() === new Date(Date.now()).getFullYear()
            ? { hour: "numeric", minute: "numeric", day: "numeric", month: 'short' }
            : { hour: "numeric", minute: "numeric", day: "numeric", month: 'short', year: 'numeric' }

      const formatter = new Intl.DateTimeFormat(i18n.language, formatOptions);
      return statuses[myEmail].typing === chat._id 
          ? i18n.t('Typing...') 
          : statuses[myEmail].online
              ? i18n.t('Online')
              : i18n.t(`Last visited`) + `: ${statusTime.getFullYear() !== new Date(Date.now()).getFullYear() ? '\n' : ''}${formatter.format(statusTime)}`
    }
           
    return ''
}

export function getStatusProp(chat: Chat|undefined, email: string, statuses: {[email: string]: UserStatus}) {
    if (!chat || chat.members.length > 2 || chat.name) 
      return ''

    let myEmail
    if (chat.members[0].email === email)
      myEmail = chat.members[1].email
    else
      myEmail = chat.members[0].email

    if (!statuses[myEmail])
      return ''
    
    return statuses[myEmail].typing === chat._id 
      ? 'typing'
      : statuses[myEmail].online
          ? 'online' 
          : ''
}

export function hasCommonChat(email: string, chatList: Chat[]) {
  for (const chat of chatList) {
    if (chat.members.length === 2 && chat.members.map(user => user.email).includes(email) && !chat.name)
      return chat._id
  }

  return ''
}

export function getAvatar(chat: Chat|undefined, email: string) {
    if (!chat) return ''
    if (chat.name) return chat.avatar || defaultAvatar
    if (chat.members[0].email === email)
      return chat.members[1].avatar

    return chat.members[0].avatar
}