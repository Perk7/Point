import { useTranslation } from 'react-i18next';

import useChatsStore from '../../../store/chats';

import { ChatItem } from '../ChatItem';

import styles from './styles.module.css';

export const DefaultList: React.FC = () => {
  const { t } = useTranslation()
  const { chatList } = useChatsStore()

  if (chatList?.length)
    return <ul className={styles.chatsList}>
            {chatList.map((item, index) => <>
              <ChatItem key={item._id || index} chat={item} />
            </>)}
  </ul>
  else 
    return <>
      <h3 className={styles.chatsListTitle}>{t('Start chating')}</h3>    
      <span className={styles.arrowStartChating}>↑</span>
    </>
}
