import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router';
import { useTranslation } from 'react-i18next';

import defaultAvatar from '../../../assets/images/default_avatar.svg';

import { Chat } from '../../../types/chats';

import useAuthStore from '../../../store/auth';
import useChatsStore from '../../../store/chats';
import useFriendsStore from '../../../store/friends';
import useMainStore from '../../../store/main';

import { getValidFriendName } from '../../../utils/friendsCheck';
import { getStatus, getAvatar, getChatName, getStatusProp } from '../../../utils/chatGetters';

import styles from './styles.module.css';

type ChatItemProps = {
  chat: Chat
}

const statusClasses = {
  'typing': styles.typing,
  '': '',
  'online': styles.online
}

export const ChatItem: React.FC<ChatItemProps> = ({ chat }) => {
  const navigate = useNavigate()
  const { t } = useTranslation()
  const { selectedChat, selectChat, userStatuses } = useChatsStore()
  const { selectNavPage } = useMainStore()
  const { friends } = useFriendsStore()
  const { email } = useAuthStore()
  const [loaded, setLoaded] = useState(false)

  const [status, setStatus] = useState<'typing'|''|'online'>('')
  const [unread, setUnread] = useState(0)
 
  function getLastUpdatedMessage(chat: Chat) {
    if (!chat.lastUpdated?.text) return ''
    
    let result = chat.lastUpdated.text?.slice(0, 18)
    if (result?.length < chat.lastUpdated.text?.length)
      result += '...'
    
    if (chat.lastUpdated.sender === email)
      return t('You') + ': ' + result
    
    const sender = chat.members.find(item => item.email === chat.lastUpdated?.sender)
    if (chat.name && sender) {
      return getValidFriendName(
          sender.email, 
          sender.username,
          friends
        ) + ': ' + result
    }
    return result
  }

  useEffect(() => {
    setUnread(chat.unreadCounts?.[email] || 0)
  }, [ chat ])

  useEffect(() => {
    setStatus(getStatusProp(chat, email, userStatuses))
  }, [ userStatuses ])

  function openChat() {
    selectChat(chat._id)
    selectNavPage('chat')
    navigate('/#chat')
  }

  return (  
    <li onClick={openChat} className={`${styles.item} ${selectedChat?._id === chat._id ? styles.active : ""}`}>
      {!loaded && <img className={statusClasses[status]} src={defaultAvatar} alt="Avatar" />}
      <img className={statusClasses[status]} src={getAvatar(chat, email)} alt="Avatar" onLoad={() => {setLoaded(true)}} hidden={!loaded} />
      <div className={styles.chatItemContent}>
        <h3>{getChatName(chat, email, friends)}</h3>
        <span>{getLastUpdatedMessage(chat) || getStatus(chat, email, userStatuses)}</span>
      </div>
      <div className={styles.chatItemStatus}>
        {unread
          ? <div className={styles.unreadCount}>{unread < 100 ? unread : '99+'}</div>
          : (chat.lastUpdated?.sender === email && <div className={`${styles.readStatus} ${chat.lastUpdated.read.length ? styles.done : ''}`}></div>)
        }
      </div>
    </li>
  );
}
