import { useEffect, useState, useRef } from 'react';
import { useNavigate } from 'react-router';

import useAuthStore from '../../../store/auth';
import useChatsStore from '../../../store/chats';
import useMainStore from '../../../store/main';

import { messageControlType, CreatingChat } from '../../../types/chats';

import { MsgInput } from '../MsgInput';
import { IconButton } from '../../ui/IconButton';

//import attachIcon from '../../../assets/images/attach_icon.svg'
import sendIcon from '../../../assets/images/send_icon.svg'
import taskIcon from '../../../assets/images/tasks_icon.svg'

import styles from './styles.module.css';

type NewMsgBlockProps = {
  control: messageControlType
  isCreating?: boolean
}

export const NewMsgBlock: React.FC<NewMsgBlockProps> = ({ control }) => {
  const navigate = useNavigate()
  const { selectedChat, selectedUserChat, createChat, selectChat, selectUserChat } = useChatsStore()
  const { selectNavPage } = useMainStore()
  const { email } = useAuthStore()
  const [message, setMessage] = useState('')
  const inputRef = useRef<HTMLSpanElement>(null);
  
  function sendMessage() {
    if (selectedChat?._id && !selectedUserChat) {
      const newMessage = {
        time: +(new Date()),
        sender: email,
        chatid: selectedChat._id,
        text: message.trim(),
        read: [],
        changed: false
      }
      setMessage('')
      control.add(newMessage)
    }
    
    if (selectedUserChat && !selectedChat?._id) {
      const chat: CreatingChat = {
        members: selectedUserChat?.members.map(user => user.email) || [],
        name: selectedUserChat?.name
      }
      createChat(chat)
        .then(id => { selectChat(id); navigate('/#chat') })
        .catch(() => alert('Error sending message'))
    }
    
    if (inputRef.current) {
      inputRef.current.focus();
    }
  }

  useEffect(() => {
    if (selectedUserChat && selectedChat?._id && message) {
      const newMessage = {
        time: +(new Date()),
        sender: email,
        chatid: selectedChat._id,
        text: message,
        read: [],
        changed: false
      }
      setMessage('')
      selectUserChat(undefined)

      if (control.ws?.readyState === WebSocket.OPEN)
        control.add(newMessage)
      else 
        setTimeout(function retrySend() {
          if (control.ws?.readyState === WebSocket.OPEN)
            control.add(newMessage)
          else 
            setTimeout(retrySend, 100)
        }, 100)
    }
  }, [ control ])

  return (
    <div className={styles.newMsgWrapper}>
      <form className={styles.newMsgBlock} onSubmit={ev => { ev.preventDefault() }}>
        <IconButton iconLink={taskIcon} onClick={selectNavPage.bind(null, 'chat-tasks')} dark />
        <MsgInput inputRef={inputRef} value={message} onChange={setMessage} send={sendMessage} />
        {/* <IconButton iconLink={attachIcon} onClick={() => {}} dark /> */}
        <IconButton
          iconLink={sendIcon} onClick={sendMessage} 
          dark submit disabled={!message} 
        />
      </form>
    </div>
  );
}
