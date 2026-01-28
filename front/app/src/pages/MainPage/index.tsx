import { useEffect, useRef } from 'react';
import { useNavigate } from 'react-router';

import useAuthStore from '../../store/auth';
import useChatsStore from '../../store/chats';
import useFriendsStore from '../../store/friends';
import useMainStore from '../../store/main';

import styles from './styles.module.css';
import { NavBar } from '../../components/NavBar';
import { ChatsList } from '../../components/ChatsList';
import { ChatPage } from '../../components/ChatPage';
import { Tasks } from '../../components/Tasks';
import { Profile } from '../../components/Profile';
import { StatusControl } from '../../types/status';
import { getDeviceType } from '../../utils/deviceType';

export default function MainPage() {
  const { verifyToken, email } = useAuthStore()
  const { chatList, trackingUsers, watchChatList, watchUserStatuses, sendMyStatus } = useChatsStore()
  const { selectedNavPage } = useMainStore()
  const { friends } = useFriendsStore()
  const navigate = useNavigate()
  const chatSocket = useRef<WebSocket|null>(null)
  const userStatusesSocket = useRef<StatusControl|null>(null)

  useEffect(() => {
    verifyToken(email)
      .catch(() => { navigate('/auth') })
  }, [])

  useEffect(() => { 
    sendMyStatus({
      lastVisited: Date.now(),
      online: true,
      typing: ''
    })

    if (chatSocket.current)
      chatSocket.current.close()

    chatSocket.current = watchChatList()
    userStatusesSocket.current = watchUserStatuses()

    const handleBeforeUnload = () => {
      sendMyStatus({
        lastVisited: Date.now(),
        online: false,
        typing: ''
      })
    }

    const handleVisibilityChange = () => {
      if (getDeviceType() === 'mobile')
        sendMyStatus({
          lastVisited: Date.now(),
          online: document.visibilityState !== 'hidden',
          typing: ''
        })
    }

    window.addEventListener('beforeunload', handleBeforeUnload)
    document.addEventListener('visibilitychange', handleVisibilityChange)

    return () => {
      window.removeEventListener('beforeunload', handleBeforeUnload)
      document.removeEventListener('visibilitychange', handleVisibilityChange)

      if (chatSocket.current) {
        chatSocket.current.close()
        chatSocket.current = null
      }
      if (userStatusesSocket.current?.ws) {
        userStatusesSocket.current.ws.close()
        userStatusesSocket.current = null
      }
    }
  }, [])

  useEffect(() => {
    for (const user of friends) {
      if (!trackingUsers.includes(user.email))
        userStatusesSocket.current?.addEmail(user.email)
    }

    setTimeout(() => {
      for (const chat of chatList) {
        for (const user of chat.members) {
          if (!trackingUsers.includes(user.email))
            userStatusesSocket.current?.addEmail(user.email)
        }
      }
    }, 0)
  }, [ chatList, friends ])

  return (
    <div className={styles.page}>
      {window.outerWidth > 750 ? <>
        <NavBar />
        {['chats', 'profile', 'chat'].includes(selectedNavPage) && <>
          {['chat', 'chats'].includes(selectedNavPage) ? <ChatsList /> : <Profile />}
          <ChatPage />
        </>}
        {selectedNavPage === 'tasks' && 
          <Tasks />
        }
        {selectedNavPage === 'chat-tasks' && 
          <Tasks mode='chats' />
        }
      </> : <>
        {selectedNavPage === 'chats' && 
          <ChatsList />
        }
        {selectedNavPage === 'profile' &&
          <Profile />
        }
        {selectedNavPage === 'chat' &&
          <ChatPage />
        }
        {selectedNavPage === 'tasks' && 
          <Tasks />
        }
        {selectedNavPage === 'chat-tasks' && 
          <Tasks mode='chats' />
        }
        {selectedNavPage !== 'chat' &&
          <NavBar />
        }
      </>}
    </div>
  );
};