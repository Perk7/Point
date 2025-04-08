import defaultAvatar from '../../../assets/images/default_avatar.svg';

import styles from './styles.module.css';

type ChatItemProps = {
  name: string,
  message: string,
  avatar?: string,
  isActive?: boolean,
  isSpecial?: boolean
}

export const ChatItem: React.FC<ChatItemProps> = ({ name, message, avatar, isActive, isSpecial }) => {
  
  return (
    <li className={`${styles.item} ${isActive ? styles.active : ""}`}>
      <img src={avatar || defaultAvatar} alt="Avatar" />
      <div className={styles.chatItemContent}>
        <h3>{name}</h3>
        <span className={isSpecial ? styles.special : ''}>{message}</span>
      </div>
      <div className={styles.chatItemStatus}></div>
    </li>
  );
}
