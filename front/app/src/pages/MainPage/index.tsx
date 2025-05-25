import { useEffect, useRef } from 'react';
import { useNavigate } from 'react-router';

import useAuthStore from '../../store';

import styles from './styles.module.css';
import { NavBar } from '../../components/NavBar';
import { ChatsList } from '../../components/ChatsList';
import { ChatPage } from '../../components/ChatPage';
import { Tasks } from '../../components/Tasks';
import { Profile } from '../../components/Profile';
import { StatusControl } from '../../types/status';

export default function MainPage() {
  const { email, chatList, trackingUsers, friends, verifyToken, watchChatList, selectedNavPage, watchUserStatuses, sendMyStatus } = useAuthStore()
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
        reading: ''
      })

    if (chatSocket.current)
      chatSocket.current.close()

    chatSocket.current = watchChatList()
    userStatusesSocket.current = watchUserStatuses()

    window.addEventListener('beforeunload', () => {
      sendMyStatus({
        lastVisited: Date.now(),
        online: false,
        reading: ''
      })
    })

    return () => {
      if (chatSocket.current) {
        chatSocket.current.close()
        chatSocket.current = null
      }
      if (userStatusesSocket.current?.ws) {
        userStatusesSocket.current.ws.close()
        chatSocket.current = null
      }
  }}, [])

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