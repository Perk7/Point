import { useTranslation } from 'react-i18next';

import { chatItem } from '../../../../types/chats';

import { ChatItem } from '../ChatItem';

import styles from './styles.module.css';

type SearchListProps = {
  foundChats: chatItem[]
}

export const SearchList: React.FC<SearchListProps> = ({ foundChats }) => {
  const { t } = useTranslation()

  if (foundChats.length)
    return <ul className={styles.chatsList}>
            {foundChats.map(item => 
              <ChatItem name={item.username} message='' avatar={item.avatar}  />
            )}
           </ul> 
  else
    return <h3 className={styles.chatsListTitle}>{t('Nothing not found')}</h3>
}
