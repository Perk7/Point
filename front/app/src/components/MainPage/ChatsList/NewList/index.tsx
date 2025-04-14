import { useTranslation } from 'react-i18next';

import { friendItem, friendToolMode } from '../../../../types/chats';

import { UserItem } from '../UserItem';

import styles from './styles.module.css';

type NewListProps = {
  foundUsers: friendItem[]|null,
  setToolMode: (value: friendToolMode) => void, 
  friends: friendItem[], 
  suggested: friendItem[],  
  setSelectedUser: (value: friendItem) => void
}

export const NewList: React.FC<NewListProps> = ({ 
  foundUsers, setToolMode, friends, suggested, setSelectedUser
}) => {

  const { t } = useTranslation()

  if (foundUsers?.length) 
    return <ul className={styles.chatsList}>
            {foundUsers.map(item =>
              <UserItem key={item.email} setMode={setToolMode} email={item.email} name={item.username} avatar={item.avatar} setUser={setSelectedUser} />
            )}
           </ul>
  else 
    return <>
              {!!friends.length && <>
                <h3 className={styles.chatsListTitle}>{t('Selected')}:</h3>
                <ul className={styles.chatsList}>
                  {friends.sort((a, b) => a.username.localeCompare(b.username)).map(item =>
                    <UserItem key={item.email} setMode={setToolMode} email={item.email} name={item.username} avatar={item.avatar} friend setUser={setSelectedUser} />
                  )}
                </ul>
              </>}
              {!!suggested.length && <>
                <hr />
                <h3 className={styles.chatsListTitle}>{t("Can be familiar")}:</h3>
                <ul className={styles.chatsList}>
                  {suggested.map(item =>
                    <UserItem key={item.email} setMode={setToolMode} email={item.email} name={item.username} avatar={item.avatar} setUser={setSelectedUser} />
                  )}
                </ul> 
              </>}
              {(!suggested.length && !friends.length && !foundUsers) && 
                <h3 className={styles.chatsListTitle}>{t('Start chating')} ↑</h3>
              }
              {(!suggested.length && !friends.length && foundUsers) && 
                <h3 className={styles.chatsListTitle}>{t('Nothing not found')}</h3>
              }
           </>
}
