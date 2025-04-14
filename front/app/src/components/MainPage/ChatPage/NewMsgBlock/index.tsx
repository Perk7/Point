import { useState } from 'react';

import { MsgInput } from '../MsgInput';
import { IconButton } from '../../../ui/IconButton';

import attachIcon from '../../../../assets/images/attach_icon.svg'
import sendIcon from '../../../../assets/images/send_icon.svg'
import taskIcon from '../../../../assets/images/tasks_icon.svg'

import styles from './styles.module.css';

export const NewMsgBlock: React.FC = () => {
  const [message, setMessage] = useState('')
  
  return (
    <div className={styles.newMsgWrapper}>
      <form className={styles.newMsgBlock} onSubmit={ev => { ev.preventDefault() }}>
        <IconButton iconLink={taskIcon} onClick={() => {}} dark />
        <MsgInput value={message} onChange={setMessage} />
        <IconButton iconLink={attachIcon} onClick={() => {}} dark />
        <IconButton 
          iconLink={sendIcon} onClick={() => {}} 
          dark submit disabled={!message} 
        />
      </form>
    </div>
  );
}
