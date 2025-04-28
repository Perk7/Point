import { RefObject, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { TooltipRefProps } from 'react-tooltip';
import { FadeLoader } from 'react-spinners';
import FlatList from 'flatlist-react/lib';

import useAuthStore from '../../../../store';
import { Message as MessageType } from '../../../../types/chats';
import { getDateLabel } from '../../../../utils/dateParser';

import { Message } from '../Message';

import styles from './styles.module.css';

type MessagesListProps = {
  messages: MessageType[],
  tooltipRef: RefObject<TooltipRefProps|null>
}

type MessageListItem = { type: 'msg'; key: string; message: MessageType; avatar: string; username: string; }
type DateListItem = { type: 'date'; key: string; label: string }
type ItemsList = Array<MessageListItem | DateListItem>

export const MessagesList: React.FC<MessagesListProps> = ({ messages, tooltipRef }) => {
  const { t } = useTranslation()
  const { email, selectedChat, selectedUserChat } = useAuthStore()
  const [items, setItems] = useState<ItemsList|null>(null)
  const [isLoading, setLoading] = useState(true)

  useEffect(() => {
    let lastDateKey: string|null = null
    let lastMessage: MessageListItem|null = null

    const newItems: ItemsList = []
    messages.forEach(msg => {
      const date = new Date(msg.time)
      const dateKey = date.toISOString().slice(0, 10)

      if (dateKey !== lastDateKey) {
        newItems.push({
          type: 'date',
          key: `date-${dateKey}`,
          label: getDateLabel(date),
        })
        lastDateKey = dateKey
      }
      
      if (lastMessage?.message.sender === msg.sender) {
        lastMessage.avatar = 'offset'
      }

      lastMessage = {
        type: 'msg',
        key: msg._id || msg.time.toString(),
        message: msg,
        avatar: avatarForMessage(msg.sender),
        username: lastMessage?.message.sender === msg.sender ? '' : usernameForMessage(msg.sender)
      }
      newItems.push(lastMessage)
    })
    setItems(newItems)
  }, [ messages ])

  useEffect(() => {
    setLoading(!items)
  }, [ items ])

  function avatarForMessage(sender: string) {
    const chat = selectedChat || selectedUserChat;
    if (chat)
      return chat.members.filter(user => user.email === sender)[0]?.avatar ?? ''
    return ''
  }

  function usernameForMessage(sender: string) {
    const chat = selectedChat || selectedUserChat;
    if (chat)
      return chat.members.filter(user => user.email === sender)[0]?.username ?? ''
    return ''
  }
  
  if (isLoading)
    return <FadeLoader cssOverride={{margin: 'auto', marginBottom: "5rem", width: '3rem' }} color='#FFF' />

  return (
    <div className={styles.messagesBlock}>
    <FlatList
      reversed
      list={items || []}
      renderItem={item =>
        item.type === 'date' ? (
          <div className={styles.messagesTime} key={item.key}>
            {item.label}
          </div>
        ) : (
          <Message
            tooltipRef={tooltipRef}
            key={item.key}
            message={item.message}
            isOpp={item.message.sender !== email}
            groupAvatar={selectedChat?.name && item.avatar}
            groupUsername={selectedChat?.name && item.username}
          />
        )
      }
      renderWhenEmpty={() => 
        <h1 className={styles.chatBlockTitle}>
          {t(`There's no messages yet`)}
        </h1>
      }
    />
    </div>
  )
}
