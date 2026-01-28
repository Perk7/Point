import { Tooltip, TooltipRefProps } from 'react-tooltip';
import { useTranslation } from 'react-i18next';
import { RefObject } from 'react';

import useChatsStore from '../../../store/chats';

import { messageControlType } from '../../../types/chats';

import styles from './styles.module.css';

type MessageTooltipProps = {
  control: messageControlType,
  ref: RefObject<TooltipRefProps|null>
}

export const MessageTooltip: React.FC<MessageTooltipProps> = ({ ref, control }) => {
  const { tooltipMessage, setTooltipMessage, selectedMessages, deleteChat, selectedChat } = useChatsStore()
  const { t } = useTranslation()

  function handleCopy() {
    navigator.clipboard.writeText(tooltipMessage?.text || '')
    ref.current?.close()
  }

  function handleDelete() {
    if (selectedChat?._id && selectedMessages.length === 1 && selectedMessages[0]._id === tooltipMessage?._id)
      deleteChat(selectedChat._id)
    else if (tooltipMessage?._id)
      control.remove(tooltipMessage?._id)
    ref.current?.close()
  }

  return (
    <Tooltip
      ref={ref}
      clickable place='right-start'
      offset={15} wrapper='div'
      className={styles.tooltip}
      noArrow openOnClick
      afterHide={() => setTooltipMessage(null)}
    >
      <button onClick={handleCopy}>{t('Copy')}</button>
      <button onClick={handleDelete}>{t('Delete')}</button>
    </Tooltip>
  );
}
