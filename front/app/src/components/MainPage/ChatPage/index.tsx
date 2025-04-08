import { ChatInfoCard } from '../ChatInfoCard';
import { Message } from '../Message';
import { NewMsgBlock } from '../NewMsgBlock';

import styles from './styles.module.css';

export const ChatPage: React.FC = () => {

  return (
    <div className={styles.chatBlock}>
      <ChatInfoCard name='User_1' status='Был в сети 20:12' />
      <div className={styles.messagesBlock}>
        <Message 
          time={1744102713673} isOpp 
          text={`Hello, whas'up?`} 
        />
        <Message 
          time={1744102513673} 
          text={`There is a good way`} 
        />
        <Message 
          time={1744102113673} 
          text={`I'll have 2 number 9s,\na number 9 large,\na number 6 with extra dip,\na number 7,\ntwo numbers 45s,\none with cheese,\nand a large soda`} 
        />
        <div className={styles.messagesTime}>6 апреля</div>
      </div>
      <NewMsgBlock />
    </div>
  );
}
