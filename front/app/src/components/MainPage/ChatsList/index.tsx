import { useEffect, useState } from 'react';
import { FadeLoader } from 'react-spinners';
import { useTranslation } from 'react-i18next';

import { SearchBlock } from './SearchBlock';
import { SelectedTooltip } from './SelectedTooltip';

import { chatItem, chatListMode, friendItem, friendToolMode } from '../../../types/chats';
import useAuthStore from '../../../store';

import styles from './styles.module.css';
import { Alert } from '../../ui/Alert';
import { DefaultList } from './DefaultList';
import { NewList } from './NewList';
import { SearchList } from './SearchList';

export const ChatsList: React.FC = () => { 
  const { t } = useTranslation()
  const {friends, updateFriendsList, getSimilarUsers } = useAuthStore()

  const [chatList, setChatList] = useState<Array<chatItem>>([])
  const [foundChats, setFoundChats] = useState<Array<chatItem>>([])
  const [foundUsers, setFoundUsers] = useState<Array<friendItem>|null>(null)
  const [suggested, setSuggested] = useState<Array<friendItem>>([])

  const [selectedUser, setSelectedUser] = useState<friendItem|null>(null)

  const [toolMode, setToolMode] = useState<friendToolMode>('add');
  const [mode, setMode] = useState<chatListMode>('default')

  const [searchString, setSearchString] = useState('')
  const [error, setError] = useState('')
  const [isLoading, setLoading] = useState(true)

  useEffect(() => {
    switch (mode) {
      case 'default':
        setLoading(true)
        setChatList([])
        setLoading(false)
        break;
      case 'new':
        setLoading(true)
        updateFriendsList()
          .then(updateSuggested, () => setError("Error load selected"))
          .finally(() => { setLoading(false) })
        break;
    }
  }, [mode])

  function updateSuggested() {
    getSimilarUsers()
    .then(users => { if (users) setSuggested(users); }, () => setSuggested([]))
    .catch(() => setError("Error load selected"))
  }

  function renderList() {
    if (isLoading) 
      return <FadeLoader cssOverride={{margin: 'auto', marginTop: "5rem" }} color='#FFF' />
    if (error)
      <h3 className={styles.chatsListTitle}><Alert onDark success={false} message={t(error)} /></h3>

    switch (mode) {
      case 'default':
        return <DefaultList chatList={chatList} />
      case 'new':
        return  <NewList 
                  foundUsers={foundUsers} setToolMode={setToolMode} 
                  friends={friends} suggested={suggested}
                  setSelectedUser={setSelectedUser}
                />
      case 'search':
        return <SearchList foundChats={foundChats} />
    }
  }

  return (
    <div className={styles.chatsBlock}>
      <SearchBlock 
        mode={mode} setMode={setMode} 
        chatList={chatList} setFoundChats={setFoundChats} 
        setFoundUsers={setFoundUsers} 
        setError={setError} setLoading={setLoading} 
        searchString={searchString} setSearchString={setSearchString}
      /> 
      <div className={styles.chatsBlockScroll}>
        {renderList()}
      </div>
      <SelectedTooltip 
          clearSearch={() => { setFoundUsers(null); setSearchString(''); updateSuggested() }} 
          email={selectedUser?.email || ''} name={selectedUser?.username || ''} mode={toolMode}
      />
    </div>
  );
}
