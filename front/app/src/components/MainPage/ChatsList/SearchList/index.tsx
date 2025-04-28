import { useTranslation } from 'react-i18next';

import { Chat } from '../../../../types/chats';

import { ChatItem } from '../ChatItem';

import styles from './styles.module.css';

type SearchListProps = {
  foundChats: Chat[]
}

export const SearchList: React.FC<SearchListProps> = ({ foundChats }) => {
  const { t } = useTranslation()

  if (foundChats.length)
    return <ul className={styles.chatsList}>
            {foundChats.map(item => 
              <ChatItem _id={item._id || ''} name={item.name || ''} message='' avatar={item.avatar}  />
            )}
           </ul> 
  else
    return <h3 className={styles.chatsListTitle}>{t('Nothing not found')}</h3>
}
