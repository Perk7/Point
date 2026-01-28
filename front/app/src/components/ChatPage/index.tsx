import { useTranslation } from 'react-i18next';
import { useEffect, useRef } from 'react';
import { TooltipRefProps } from 'react-tooltip';
import { useNavigate } from 'react-router';

import useChatsStore from '../../store/chats';
import useMainStore from '../../store/main';
import { messageControlType } from '../../types/chats';

import { ChatInfoCard } from './ChatInfoCard';
import { MessagesList } from './MessagesList';
import { MessageTooltip } from './MessageTooltip';
import { NewMsgBlock } from './NewMsgBlock';

import styles from './styles.module.css';

export const ChatPage: React.FC = () => {
  const navigate = useNavigate()
  const { selectedChat, selectedUserChat, selectChat, selectedMessages, watchMessageList } = useChatsStore()
  const { selectNavPage } = useMainStore()
  const messageControl = useRef<messageControlType>({ add: () => {}, update: () => {}, remove: () => {}, loadPrevious: () => {}, read: () => {} })
  const { t } = useTranslation()
  const tooltipRef = useRef<TooltipRefProps>(null)

  useEffect(() => {
    if (messageControl.current?.ws)
      messageControl.current.ws.close()

    messageControl.current = watchMessageList()

    return () => {
      if (messageControl.current?.ws)
        messageControl.current.ws.close()
    }
  }, [selectedChat?._id])

  useEffect(() => {
    if (!(selectedChat || selectedUserChat) && window.outerWidth <= 750) {
      selectChat(undefined)
      selectNavPage('chats')
      navigate('/#chats')
    }

  }, [ selectedChat, selectedUserChat ])

  return (
    <div className={styles.chatBlock}>
      {(selectedChat || selectedUserChat) ? <>
        <ChatInfoCard />
        <MessagesList readMessages={messageControl.current.read} loadMore={messageControl.current.loadPrevious} messages={selectedChat ? selectedMessages || [] : []} tooltipRef={tooltipRef} />
        <NewMsgBlock control={messageControl.current} />
      </> : <h1 className={styles.chatBlockTitle}>{t('Select chat')}</h1>}
      <MessageTooltip ref={tooltipRef} control={messageControl.current} />
    </div>
  );
}
