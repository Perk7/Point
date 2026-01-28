import { RefObject, useEffect, useState, useRef, useLayoutEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { PulseLoader } from 'react-spinners';
import { TooltipRefProps } from 'react-tooltip';
import FlatList from 'flatlist-react/lib';

import bottomIcon from '../../../assets/images/bottom_icon.svg'
import defaultAvatar from '../../../assets/images/default_avatar.svg'

import useAuthStore from '../../../store/auth';
import useChatStore from '../../../store/chats';
import useFriendsStore from '../../../store/friends';
import useMainStore from '../../../store/main';

import { Message as MessageType } from '../../../types/chats';
import { useDebounce } from '../../../hooks/useDebounce';
import { getDateLabel } from '../../../utils/dateParser';
import { getValidFriendName } from '../../../utils/friendsCheck';

import { Message } from '../Message';
import { IconButton } from '../../ui/IconButton';

import styles from './styles.module.css';

type MessagesListProps = {
  messages: MessageType[],
  loadMore: (timestamp: number) => void,
  readMessages: (messages: string[]) => void,
  tooltipRef: RefObject<TooltipRefProps|null>
}

type MessageListItem = { type: 'msg'; key: string; message: MessageType; avatar: string; username: string; }
type DateListItem = { type: 'date'; key: string; label: string }
type DividerItem = { type: 'divider'; key: string; label: string }
type ItemsList = Array<MessageListItem | DateListItem | DividerItem>

export const MessagesList: React.FC<MessagesListProps> = ({ messages, tooltipRef, loadMore, readMessages }) => {
  const { t } = useTranslation()
  const { email } = useAuthStore()
  const { selectedChat, selectedUserChat } = useChatStore()
  const { language } = useMainStore()
  const { friends } = useFriendsStore()
  const [items, setItems] = useState<ItemsList|null>(null)
  
  const [currentScroll, setCurrentScroll] = useState(0)
  const listRef = useRef<HTMLDivElement>(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const [shouldScrollToUnread, setShouldScrollToUnread] = useState(false);

  const [unreadIds, setUnreadIds] = useState<Set<string>>(new Set())
  const observerRef = useRef<IntersectionObserver | null>(null)
  const messagesMapRef = useRef<Map<string, MessageType>>(new Map())

  const [allowToObserver, setAllowToObserver] = useState(false)
  
  const debouncedRead = useDebounce((ids: string[]) => {
    readMessages(ids)
    setUnreadIds(prev => {
      const newSet = new Set(prev)
      ids.forEach(id => newSet.delete(id))
      return newSet
    })
  }, 500)

  useEffect(() => {
    if (!allowToObserver)
      return
    messagesMapRef.current = new Map(messages.map(msg => [msg._id || msg.time.toString(), msg]))
    
    observerRef.current = new IntersectionObserver(
      entries => {
        const newIds = entries
          .filter(entry => entry.isIntersecting)
          .map(entry => entry.target.id)
          .filter(id => {
            const msg = messagesMapRef.current.get(id)
            return msg && msg.sender !== email && !msg.read.includes(email)
          })
        
        if (newIds.length > 0) {
          setUnreadIds(prev => new Set([...prev, ...newIds]))
        }
      },
      {
        root: listRef.current,
        rootMargin: window.outerWidth > 750 ? '-100px 0px -60px 0px' : '-70px 0px 50px 0px',
        threshold: window.outerWidth > 750 ? 0.1 : 1,
      }
    )

    return () => {
      observerRef.current?.disconnect()
    }
  }, [messages, email, allowToObserver])

  useEffect(() => {
    const observer = observerRef.current
    if (!observer || !allowToObserver) 
      return

    const messageElements = Array.from(
      listRef.current?.querySelectorAll('[data-message-id]') || []
    )

    messageElements.forEach(element => {
      const messageId = element.getAttribute('data-message-id')
      const msg = messagesMapRef.current.get(messageId || '')
      
      if (msg && msg.sender !== email && !msg.read.includes(email)) {
        observer.observe(element)
      }
    })

    return () => {
      messageElements.forEach(element => observer.unobserve(element))
    }
  }, [items, allowToObserver])

  useEffect(() => {
    if (unreadIds.size > 0) {
      debouncedRead(Array.from(unreadIds))
    }
  }, [unreadIds, debouncedRead])

  useEffect(() => {
    let lastDateKey: string|null = null
    let lastMessage: MessageListItem|null = null

    let hasAddedDivider = false;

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

      if (msg.sender !== email && !msg.read.includes(email) && !hasAddedDivider && shouldScrollToUnread) {
        newItems.push({
          type: 'divider',
          key: 'divider-unread',
          label: t('New messages'),
        });
        hasAddedDivider = true;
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
  }, [ messages, language ])

  useEffect(() => {
    setShouldScrollToUnread(true)
    setAllowToObserver(false)
    setLoadingMore(true)
    setCurrentScroll(0)
  }, [ selectedChat?._id ])

  useLayoutEffect(() => {
    setTimeout(() => {
      if (listRef.current && items?.length) {
        const divider = listRef.current.querySelector('[data-key="divider-unread"]');
        
        if (shouldScrollToUnread && divider) {
          divider.scrollIntoView({ behavior: 'auto', block: 'end' });
          setShouldScrollToUnread(false);
          setTimeout(setAllowToObserver.bind(null, true), 200)
        } else  {
          listRef.current.scrollTo(0, currentScroll || 0)
        }
        if (!divider) {
          setTimeout(setAllowToObserver.bind(null, true), 200)
        }
      }
      setTimeout(setLoadingMore.bind(null, false), 200)
    }, 50)
  }, [ items ])

  function avatarForMessage(sender: string) {
    const chat = selectedChat || selectedUserChat;
    if (chat) {
      const inMembers = chat.members.filter(user => user.email === sender)[0]?.avatar 
      if (inMembers) return inMembers

      const inFriends = friends.filter(user => user.email === sender)[0]?.avatar 
      if (inFriends) return inFriends
      
      return defaultAvatar
    }
    return ''
  }

  function usernameForMessage(sender: string) {
    const chat = selectedChat || selectedUserChat;
    if (chat)
      return getValidFriendName(
        sender, 
        chat.members.filter(user => user.email === sender)[0]?.username ?? '',
        friends
      )
    return ''
  }

  function handleScroll() {
    setCurrentScroll(listRef.current?.scrollTop || 0)
    if (messages.length % 100 || !listRef.current || !messages.length || loadingMore) return
    const list = listRef.current
    
    if (Math.abs(list.scrollTop + (list.scrollHeight - list.clientHeight)) < 50) {
      setLoadingMore(true)
      loadMore(messages[0].time)
    }
  }

  function scrollToStart() {
    if (listRef.current)
      listRef.current.scrollTo({ top: 0, left: 0, behavior: "smooth" })
  }
  
  return (
    <div
      ref={listRef} 
      className={styles.messagesBlock}
      onScroll={handleScroll}
    >
    {loadingMore && <div className={styles.loadingOverlay}><PulseLoader color='#FFF' /></div>}
    <FlatList
      reversed
      list={items || []}
      renderItem={item =>
        item.type === 'date' ? (
          <div className={styles.messagesTime} key={item.key}>
            {item.label}
          </div>
        ) : item.type === 'divider' ? (
          <div className={styles.divider} data-key={item.key} key={item.key}>
            <span>{item.label}</span>
          </div>
        ) : (
          <Message
            tooltipRef={tooltipRef}
            data-message-id={item.message._id || item.message.time.toString()}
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
    {currentScroll < -800 && <>
      <IconButton 
        className={styles.btnToBottom}
        onClick={scrollToStart} 
        iconLink={bottomIcon} 
      />
      {!!selectedChat?.unreadCounts?.[email] && <div className={styles.btnToBottomUnread}></div>}
    </>}
    </div>
  )
}
