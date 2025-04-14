import { useState } from 'react';
import defaultAvatar from '../../../../assets/images/default_avatar.svg';

import styles from './styles.module.css';

type ChatItemProps = {
  name: string,
  message: string,
  avatar?: string,
  isActive?: boolean,
  isSpecial?: boolean
}

export const ChatItem: React.FC<ChatItemProps> = ({ name, message, avatar, isActive, isSpecial }) => {
  const [loaded, setLoaded] = useState(false)

  return (  
    <li className={`${styles.item} ${isActive ? styles.active : ""}`}>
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
