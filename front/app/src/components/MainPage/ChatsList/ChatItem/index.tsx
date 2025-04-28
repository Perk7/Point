import { useState } from 'react';
import defaultAvatar from '../../../../assets/images/default_avatar.svg';
import useAuthStore from '../../../../store';

import styles from './styles.module.css';

type ChatItemProps = {
  _id: string,
  name: string,
  message: string,
  avatar?: string,
  isSpecial?: boolean
}

export const ChatItem: React.FC<ChatItemProps> = ({ _id, name, message, avatar='', isSpecial=false }) => {
  const { selectedChat, selectChat } = useAuthStore()
  const [loaded, setLoaded] = useState(false)

  return (  
    <li onClick={() => selectChat(_id)} className={`${styles.item} ${selectedChat?._id === _id ? styles.active : ""}`}>
      {!loaded && <img src={defaultAvatar} alt="Avatar" />}
      <img src={avatar} alt="Avatar" onLoad={() => {setLoaded(true)}} hidden={!loaded} />
      <div className={styles.chatItemContent}>
        <h3>{name}</h3>
        <span className={isSpecial ? styles.special : ''}>{message}</span>
      </div>
      <div className={styles.chatItemStatus}></div>
    </li>
  );
}
