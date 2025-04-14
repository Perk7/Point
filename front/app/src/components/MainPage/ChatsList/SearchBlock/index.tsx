import { useTranslation } from 'react-i18next';
import { useState } from 'react';

import useAuthStore from '../../../../store';
import { chatItem, chatListMode, friendItem } from '../../../../types/chats';
import { useDebounce } from '../../../../hooks/useDebounce';

import { IconButton } from '../../../ui/IconButton';

import searchIcon from '../../../../assets/images/search_icon.svg';
import addIcon from '../../../../assets/images/add_icon.svg';
import closeIcon from '../../../../assets/images/close_icon.svg';
import backIcon from '../../../../assets/images/back_icon.svg';

import styles from './styles.module.css';

type SearchBlockProps = {
  mode: 'default'|'search'|'new',
  setMode: (arg: 'default'|'search'|'new') => void,
  searchString: string,
  setSearchString: (value: string) => void,
  chatList: Array<chatItem>,
  setFoundChats: (value: Array<chatItem>) => void,
  setFoundUsers: (value: Array<friendItem>|null) => void,
  setLoading: (value: boolean) => void,
  setError: (value: string) => void
}

export const SearchBlock: React.FC<SearchBlockProps> = ({ 
  searchString, setSearchString, mode, setMode, 
  chatList, setFoundChats, setFoundUsers, setLoading, setError 
}) => {

  const { searchUsers } = useAuthStore()
  const { t } = useTranslation()
  
  const [openedSearch, setSearch] = useState(false)
  const debouncedSearchUsers = useDebounce((value: string) => {
      searchUsers(value)
        .then(result => setFoundUsers(result))
        .catch(() => setError('Search users error'))
        .finally(() => setLoading(false));
  }, 1000);

  function toggleMode(mode: chatListMode) {
    setSearch(mode !== 'default')
    setMode(mode)
    handleSearching('')
  }

  function handleSearching(value: string) {
    setSearchString(value)

    if (!value) {
      if (mode === 'new') setFoundUsers(null)
      return
    }
    
    if (value.length < 3) {
      if (mode === 'new') setFoundUsers([])
      if (mode === 'search') setFoundChats([])
      return
    }

    setLoading(true)
    if (mode === 'new') {
      debouncedSearchUsers(value)
    }

    if (mode === 'search') {
      const result = chatList.filter(item => item.username.toLowerCase().includes(value.toLowerCase()))
      setFoundChats(result)
      setLoading(false)
    }
  }

  return (
    <div className={styles.searchBlock}>
      {openedSearch
      ? <>
        <IconButton iconLink={backIcon} onClick={() => toggleMode('default')} />
        <input 
          placeholder={mode === 'search' ? t('Search') : t('Search for username/e-mail')} type="text" 
          onChange={event =>  handleSearching(event.currentTarget.value)} 
          value={searchString} 
        />
        {searchString &&  
          <IconButton iconLink={closeIcon} onClick={() =>  handleSearching('')} className={styles.clearSearchBtn} />
        }
      </>
      : <>
        <IconButton iconLink={searchIcon} onClick={() => toggleMode('search')} />
        <h2>{t('Chats')}</h2>
        <IconButton iconLink={addIcon} onClick={() => toggleMode('new')} />
      </>
      }
    </div>
  );
}
