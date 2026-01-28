import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router';

import defaultAvatar from '../../../assets/images/default_avatar.svg'
import dotMenu from '../../../assets/images/dotmenu_icon.svg'
import backIcon from '../../../assets/images/back_icon.svg'

import { getChatName, getStatus, getAvatar } from '../../../utils/chatGetters';

import useAuthStore from '../../../store/auth';
import useMainStore from '../../../store/main';
import useFriendsStore from '../../../store/friends';
import useChatStore from '../../../store/chats';

import { Avatar } from '../../ui/Avatar';
import { IconButton } from '../../ui/IconButton';
import { ChatTooltip } from '../ChatTooltip';

import styles from './styles.module.css';

export const ChatInfoCard: React.FC = () => {
  const navigate = useNavigate()
  const { email } = useAuthStore()
  const { selectNavPage, language } = useMainStore()
  const { selectChat, chatList, selectedChat, selectedUserChat, userStatuses } = useChatStore()
  const { friends } = useFriendsStore()

  const [name, setName] = useState(getChatName(selectedChat || selectedUserChat, email, friends))
  const [status, setStatus] = useState(getStatus(selectedChat || selectedUserChat, email, userStatuses))
  const [avatar, setAvatar] = useState(getAvatar(selectedChat || selectedUserChat, email))

  const [tooltipStatus, toggleTooltipStatus] = useState(false)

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

  useEffect(() => {
    toggleTooltipStatus(false)
  }, [selectedChat?._id])

  function handleOpenModal() {
    toggleTooltipStatus(!tooltipStatus)
  }

  function closeChat() {
    selectChat(undefined)
    selectNavPage('chats')
    navigate('/#chats')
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
    <ChatTooltip isOpen={tooltipStatus} close={toggleTooltipStatus.bind(null, false)} />
  </>);
}
