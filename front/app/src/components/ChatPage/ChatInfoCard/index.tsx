import { useEffect, useRef, useState } from 'react';
import { TooltipRefProps } from 'react-tooltip';

import defaultAvatar from '../../../assets/images/default_avatar.svg'
import dotMenu from '../../../assets/images/dotmenu_icon.svg'
import backIcon from '../../../assets/images/back_icon.svg'

import { getChatName, getStatus, getAvatar } from '../../../utils/chatGetters';
import useAuthStore from '../../../store';

import { Avatar } from '../../ui/Avatar';
import { IconButton } from '../../ui/IconButton';
import { ChatTooltip } from '../ChatTooltip';

import styles from './styles.module.css';

export const ChatInfoCard: React.FC = () => {
  const { email, selectNavPage, selectChat, language, chatList, selectedChat, selectedUserChat, friends, userStatuses } = useAuthStore()
  
  const [name, setName] = useState(getChatName(selectedChat || selectedUserChat, email, friends))
  const [status, setStatus] = useState(getStatus(selectedChat || selectedUserChat, email, userStatuses))
  const [avatar, setAvatar] = useState(getAvatar(selectedChat || selectedUserChat, email))

  const tooltipRef = useRef<TooltipRefProps>(null)

  useEffect(() => {
    window.addEventListener('popstate', closeChat);

    return () => {
      window.removeEventListener('popstate', closeChat);
    };
  }, []);

  useEffect(() => {
    setName(getChatName(selectedChat || selectedUserChat, email, friends))
    setStatus(getStatus(selectedChat || selectedUserChat, email, userStatuses))
    setAvatar(getAvatar(selectedChat || selectedUserChat, email))
  }, [ selectedChat, selectedUserChat, email, userStatuses, language, chatList ])

  function handleOpenModal() {
    tooltipRef.current?.open({
      anchorSelect: `[id='chat-info-overlay']`,
    })
  }

  function closeChat() {
    selectChat(undefined)
    selectNavPage('chats')
  }

  return (<>
    <div className={styles.chatInfoOverlayWrapper}>
      <div className={styles.chatInfoOverlay}>
        {window.outerWidth > 750
          ? <>
            <Avatar avatar={avatar || defaultAvatar} className={styles.avatarImage} />
            <div className={styles.chatInfoContent}>
              <h3>{name}</h3>
              <pre>{status}</pre>
            </div>
          </>
          : <>
            <IconButton iconLink={backIcon} onClick={closeChat} />
            <div className={styles.avatarWithBack}>
              <Avatar avatar={avatar || defaultAvatar} className={styles.avatarImage} />
              <div className={styles.chatInfoContent}>
                <h3>{name}</h3>
                <pre>{status}</pre>
              </div>
            </div>
          </>
        }
        <IconButton iconLink={dotMenu} onClick={handleOpenModal} id='chat-info-overlay' />
      </div>
    </div>
    <ChatTooltip ref={tooltipRef} />
  </>);
}
