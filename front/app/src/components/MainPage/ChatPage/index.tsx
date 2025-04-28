import { useTranslation } from 'react-i18next';
import { useEffect, useState, useRef } from 'react';
import { TooltipRefProps } from 'react-tooltip';

import useAuthStore from '../../../store';
import { messageControlType } from '../../../types/chats';

import { ChatInfoCard } from './ChatInfoCard';
import { MessagesList } from './MessagesList';
import { MessageTooltip } from './MessageTooltip';
import { NewMsgBlock } from './NewMsgBlock';

import styles from './styles.module.css';

export const ChatPage: React.FC = () => {
  const { selectedChat, selectedUserChat, selectedMessages, watchMessageList } = useAuthStore()
  const [messageControl, setMessageControl] = useState<messageControlType>({ add: () => {}, update: () => {}, remove: () => {}})
  const { t } = useTranslation()
  const tooltipRef = useRef<TooltipRefProps>(null)

  useEffect(() => {
    if (messageControl.ws)
      messageControl.ws.close()

    setMessageControl(watchMessageList())

    return () => {
      if (messageControl.ws)
        messageControl.ws.close()
    }
  }, [selectedChat])

  return (
    <div className={styles.chatBlock}>
      {(selectedChat || selectedUserChat) ? <>
        <ChatInfoCard />
        <MessagesList messages={selectedChat ? selectedMessages : []} tooltipRef={tooltipRef} />
        <NewMsgBlock control={messageControl} />
      </> : <h1 className={styles.chatBlockTitle}>{t('Select chat')}</h1>}
      <MessageTooltip ref={tooltipRef} control={messageControl} />
    </div>
  );
}
