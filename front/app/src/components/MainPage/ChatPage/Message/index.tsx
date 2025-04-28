import { RefObject, useEffect, useState } from 'react';
import { TooltipRefProps } from 'react-tooltip';

import { Avatar } from '../../../ui/Avatar';

import useAuthStore from '../../../../store';
import { Message as MessageType } from '../../../../types/chats';

import styles from './styles.module.css';

type MessageProps = {
  message: MessageType,
  tooltipRef: RefObject<TooltipRefProps|null>,
  isOpp?: boolean,
  groupAvatar?: string,
  groupUsername?: string,
}

export const Message: React.FC<MessageProps> = ({ isOpp=false, message, groupAvatar='', groupUsername='', tooltipRef }) => {
  const { setTooltipMessage, tooltipMessage } = useAuthStore()
  const [stringTime, setStringTime] = useState('')
  const [stringList, setStringList] = useState<Array<string>>([])

  useEffect(() => {
    const str = message.text?.toString() || ''
    setStringList(str.split('\n'))
  }, [message.text])

  useEffect(() => {
    const currentDate = new Date(message.time);
    const hours = "0" + currentDate.getHours();
    const minutes = "0" + currentDate.getMinutes();
    // const seconds = "0" + currentDate.getSeconds();
    
    setStringTime(hours.slice(-2) + ':' + minutes.slice(-2))
  }, [message.time])

  function handleContext(event: React.MouseEvent<HTMLDivElement>) {
    event.preventDefault()
    setTooltipMessage(message)
    tooltipRef.current?.open({
      anchorSelect: `[id='${message._id}']`,
    })
  }
  
  return (
    <div className={`${styles.message} ${isOpp ? styles.opp : ''}`}>
      {(groupAvatar && isOpp) && (groupAvatar === 'offset'
          ? <div className={styles.messageOffset}></div>
          : <Avatar className={styles.messageAvatar} avatar={groupAvatar} />
      )}
      <div 
        onContextMenu={handleContext} 
        id={message._id || ''}
        className={tooltipMessage?._id === message._id ? styles.selected : ''}
      >
        {(groupUsername && isOpp) && <h3>{groupUsername}</h3>}
        <div className={styles.messageText}>
          {stringList.map((line, index) => (<div key={line + index}>
            {line}
          </div>))}
        </div>
        <div className={styles.messageMeta}>
          <span>{stringTime}</span>
          {/* <img src="" alt="" /> */}
        </div>
      </div>
    </div>
  );
}
