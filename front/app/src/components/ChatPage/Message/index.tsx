import { RefObject, useEffect, useState, memo } from 'react';
import { TooltipRefProps } from 'react-tooltip';

import { Avatar } from '../../ui/Avatar';

import useChatsStore from '../../../store/chats';

import { Message as MessageType } from '../../../types/chats';

import styles from './styles.module.css';

type MessageProps = {
  message: MessageType,
  tooltipRef: RefObject<TooltipRefProps|null>,
  isOpp?: boolean,
  groupAvatar?: string,
  groupUsername?: string,
  'data-message-id'?: string;
}

const MessageComponent: React.FC<MessageProps> = ({ isOpp=false, message, groupAvatar='', groupUsername='', tooltipRef, 'data-message-id': dataMessageId }) => {
  const { setTooltipMessage, tooltipMessage } = useChatsStore()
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
    
    setStringTime(hours.slice(-2) + ':' + minutes.slice(-2))
  }, [message.time])

  function handleContext(event: React.MouseEvent<HTMLDivElement>) {
    event.preventDefault()
    setTooltipMessage(message)
    const selection = window.getSelection();
    selection?.removeAllRanges();
    tooltipRef.current?.open({
      anchorSelect: `[id='tooltip-${message._id}']`,
    })
  }
  
  return (
    <div 
      id={dataMessageId}
      data-message-id={dataMessageId}
      className={`${styles.message} ${isOpp ? styles.opp : ''}`}
    >
      {(groupAvatar && isOpp) && (groupAvatar === 'offset'
          ? <div className={styles.messageOffset}></div>
          : <Avatar className={styles.messageAvatar} avatar={groupAvatar} />
      )}
      <div 
        onContextMenu={handleContext} 
        id={'tooltip-' + (message._id || '')}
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
          {!isOpp && <span className={`${styles.readStatus} ${message.read.length ? styles.done : ''}`}></span>}
        </div>
      </div>
    </div>
  );
}

export const Message = memo(MessageComponent, (prevProps, nextProps) => {
  return (
    prevProps.message === nextProps.message &&
    prevProps.isOpp === nextProps.isOpp &&
    prevProps.groupAvatar === nextProps.groupAvatar &&
    prevProps.groupUsername === nextProps.groupUsername
  );
});