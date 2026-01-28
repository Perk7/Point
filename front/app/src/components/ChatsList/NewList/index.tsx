import { useTranslation } from 'react-i18next';
import { useState } from 'react';
import { useNavigate } from 'react-router';
import { FadeLoader } from 'react-spinners';

import { CreatingChat, friendItem, friendToolMode } from '../../../types/chats';

import useAuthStore from '../../../store/auth';
import useChatsStore from '../../../store/chats';
import useMainStore from '../../../store/main';

import { UserItem } from '../UserItem';
import { Alert } from '../../ui/Alert';
import { SubmitButton } from '../../ui/SubmitButton';
import { IconButton } from '../../ui/IconButton';
import { UserCheckbox } from '../UserCheckbox';

import backIcon from '../../../assets/images/back_icon.svg';
import addIcon from '../../../assets/images/add_icon.svg';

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
  const navigate = useNavigate()
  const { email } = useAuthStore()
  const { selectNavPage } = useMainStore()
  const { createChat, selectChat } = useChatsStore()
  const [createGroup, setCreateGroup] = useState(false)
  const [selectedUsers, changeSelectedUsers] = useState<string[]>([])
  const [groupName, setGroupName] = useState('')
  const [error, setError] = useState('')
  const [loadingNewGroup, setLoadingNewGroup] = useState(false)

  const { t } = useTranslation()

  function handleSelect(email: string) {
    if (selectedUsers.includes(email)) {
      changeSelectedUsers(selectedUsers.filter(value => value !== email))
    } else {
      changeSelectedUsers([email, ...selectedUsers])
    }
  }

  function handleNameChange(event: React.ChangeEvent<HTMLInputElement>) {
    const value = event.currentTarget.value
    if (value.match(/^[A-Za-zА-Яа-яЁё0-9_-]+$/gi) || !value)
      setGroupName(value)
  }

  function handleCreateGroup() {
    const chat: CreatingChat = {
      members: [email, ...selectedUsers],
      name: groupName,
      admin: email
    }
    setLoadingNewGroup(true)
    createChat(chat)
      .then(id => {
        setError('')
        closeNewGroup()
        selectChat(id)
        selectNavPage('chat')
        navigate('/#chat')
      })
      .catch(() => setError('Сannot create group'))
      .finally(() => setLoadingNewGroup(false))
  }
  
  function closeNewGroup() {
    setGroupName('')
    setCreateGroup(false)
  }

  if (createGroup)
    return  <>
              <div className={styles.newGroupForm}>
                {loadingNewGroup 
                ? <FadeLoader cssOverride={{margin: 'auto', marginTop: "0rem" }} color='#FFF' /> 
                : <>
                <IconButton iconLink={backIcon} onClick={closeNewGroup} />
                <input 
                    type="text" placeholder={t('nametitle')} 
                    value={groupName} onChange={handleNameChange}
                    maxLength={20}
                />
                <IconButton iconLink={addIcon} onClick={handleCreateGroup} disabled={!groupName.length || !selectedUsers.length} />
                </>}
              </div>
              <div className={styles.alertWrapper}>
                  <Alert success={false} message={t(error)} onDark />
              </div>
              <ul className={styles.chatsList}>
                  {friends.map(item =>
                    <UserCheckbox 
                        key={item.email} email={item.email} name={item.username} avatar={item.avatar}
                        isSelected={selectedUsers.includes(item.email)} select={() => handleSelect(item.email)}
                    />
                  )}
              </ul> 
            </>

  if (foundUsers?.length) 
    return <ul className={styles.chatsList}>
            {foundUsers.map(item =>
              <UserItem key={item.email} setMode={setToolMode} email={item.email} name={item.username} avatar={item.avatar} setUser={setSelectedUser} />
            )}
           </ul>
  else
    return <>
              <SubmitButton disabled={!friends.length} onClick={() => setCreateGroup(true)} className={styles.createButton}>{t('Create a group')}</SubmitButton>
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
