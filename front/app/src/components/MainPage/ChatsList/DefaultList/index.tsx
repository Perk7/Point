import { useTranslation } from 'react-i18next';

import { chatItem } from '../../../../types/chats';

import { ChatItem } from '../ChatItem';

import styles from './styles.module.css';

type DefaultListProps = {
  chatList: chatItem[]
}

export const DefaultList: React.FC<DefaultListProps> = ({ chatList }) => {
  const { t } = useTranslation()


  if (chatList?.length)
    return <ul className={styles.chatsList}>
            {chatList.map(item => 
              <ChatItem name={item.username} message={item.message} isActive={item.isActive} avatar={item.avatar} />
            )}
  </ul>
  else 
    return <>
      <h3 className={styles.chatsListTitle}>{t('Start chating')}</h3>    
      <span className={styles.arrowStartChating}>↑</span>
    </>
}
