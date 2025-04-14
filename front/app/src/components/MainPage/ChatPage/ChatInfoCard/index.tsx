import defaultAvatar from '../../../../assets/images/default_avatar.svg'
import dotMenu from '../../../../assets/images/dotmenu_icon.svg'
import { IconButton } from '../../../ui/IconButton';

import styles from './styles.module.css';

type ChatInfoCardProps = {
  name: string,
  status: string,
  avatar?: string
}

export const ChatInfoCard: React.FC<ChatInfoCardProps> = ({ name, status, avatar='' }) => {
  
  return (
    <div className={styles.chatInfoOverlayWrapper}>
      <div className={styles.chatInfoOverlay}>
        <img src={avatar || defaultAvatar} alt="Avatar" />
        <div className={styles.chatInfoContent}>
          <h3>{name}</h3>
          <span>{status}</span>
        </div>
        <IconButton iconLink={dotMenu} onClick={() => {}} disabled />
      </div>
    </div>
  );
}
