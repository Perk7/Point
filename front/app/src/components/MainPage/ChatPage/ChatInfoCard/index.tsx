import { useEffect, useState } from 'react';

import defaultAvatar from '../../../../assets/images/default_avatar.svg'
import dotMenu from '../../../../assets/images/dotmenu_icon.svg'

import { getChatName, getStatus, getAvatar } from '../../../../utils/chatGetters';
import useAuthStore from '../../../../store';

import { Avatar } from '../../../ui/Avatar';
import { IconButton } from '../../../ui/IconButton';

import styles from './styles.module.css';

export const ChatInfoCard: React.FC = () => {
  const { email, selectedChat, selectedUserChat } = useAuthStore()
  
  const [name, setName] = useState(getChatName(selectedChat || selectedUserChat, email))
  const [status, setStatus] = useState(getStatus(selectedChat || selectedUserChat))
  const [avatar, setAvatar] = useState(getAvatar(selectedChat || selectedUserChat, email))

  useEffect(() => {
    setName(getChatName(selectedChat || selectedUserChat, email))
    setStatus(getStatus(selectedChat || selectedUserChat))
    setAvatar(getAvatar(selectedChat || selectedUserChat, email))
  }, [ selectedChat, selectedUserChat ])

  return (
    <div className={styles.chatInfoOverlayWrapper}>
      <div className={styles.chatInfoOverlay}>
        <Avatar avatar={avatar || defaultAvatar} className={styles.avatarImage} />
        <div className={styles.chatInfoContent}>
          <h3>{name}</h3>
          <span>{status}</span>
        </div>
        <IconButton iconLink={dotMenu} onClick={() => {}} disabled />
      </div>
    </div>
  );
}
