import { useTranslation } from 'react-i18next';

import { Chat, Message } from '../../../../types/chats';
import useAuthStore from '../../../../store';
import { getStatus, getAvatar, getChatName } from '../../../../utils/chatGetters';

import { ChatItem } from '../ChatItem';

import styles from './styles.module.css';

type DefaultListProps = {
  chatList: Chat[]
}
export const DefaultList: React.FC<DefaultListProps> = ({ chatList }) => {
  const { t } = useTranslation()
  const { email } = useAuthStore()

  function getLastUpdatedMessage(chat: Chat) {
    if (!chat.lastUpdated?.text) return ''
    
    let result = chat.lastUpdated.text?.slice(0, 13)
    if (result?.length < chat.lastUpdated.text?.length)
      result += '...'
    
    if (chat.lastUpdated.sender === email)
      result = t('You') + ': ' + result
    else if (chat.name)
      result = chat.members.find(item => item.email === chat.lastUpdated?.sender)?.username + ': ' + result
    
    return result
  }

  if (chatList?.length)
    return <ul className={styles.chatsList}>
            {chatList.map((item, index) => 
              <ChatItem key={item._id || index}
                  name={getChatName(item, email)} avatar={getAvatar(item, email)} _id={item._id || ''} 
                  message={getLastUpdatedMessage(item) || getStatus(item)}
              />
            )}
  </ul>
  else 
    return <>
      <h3 className={styles.chatsListTitle}>{t('Start chating')}</h3>    
      <span className={styles.arrowStartChating}>↑</span>
    </>
}
