import { useEffect, useState } from 'react';

import useAuthStore from '../../../../store';
import { messageControlType, CreatingChat } from '../../../../types/chats';

import { MsgInput } from '../MsgInput';
import { IconButton } from '../../../ui/IconButton';

import attachIcon from '../../../../assets/images/attach_icon.svg'
import sendIcon from '../../../../assets/images/send_icon.svg'
import taskIcon from '../../../../assets/images/tasks_icon.svg'

import styles from './styles.module.css';

type NewMsgBlockProps = {
  control: messageControlType
  isCreating?: boolean
}

export const NewMsgBlock: React.FC<NewMsgBlockProps> = ({ control }) => {
  const { email, selectedChat, selectedUserChat, createChat, selectChat, selectUserChat } = useAuthStore()
  const [message, setMessage] = useState('')
  
  function sendMessage() {
    if (selectedChat?._id && !selectedUserChat) {
      const newMessage = {
        time: +(new Date()),
        sender: email,
        chatid: selectedChat._id,
        text: message,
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
        .then(id => selectChat(id))
        .catch(() => alert('Error sending message'))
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
        <IconButton iconLink={taskIcon} onClick={() => {}} dark />
        <MsgInput value={message} onChange={setMessage} />
        <IconButton iconLink={attachIcon} onClick={() => {}} dark />
        <IconButton 
          iconLink={sendIcon} onClick={sendMessage} 
          dark submit disabled={!message} 
        />
      </form>
    </div>
  );
}
