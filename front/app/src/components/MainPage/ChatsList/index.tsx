import { ChatItem } from '../ChatItem';
import { SearchBlock } from '../SearchBlock';

import styles from './styles.module.css';

export const ChatsList: React.FC = () => {

  return (
    <div className={styles.chatsBlock}>
      <SearchBlock />
      <ul className={styles.chatsList}>
        <ChatItem name='User_1' message="Hello, whas'up?" isActive  />
        <ChatItem name='User_2' message="Photo" isSpecial  />
      </ul>
    </div>
  );
}
