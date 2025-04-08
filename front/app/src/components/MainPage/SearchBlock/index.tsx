import { useTranslation } from 'react-i18next';
import { useState } from 'react';

import searchIcon from '../../../assets/images/search_icon.svg';
import addIcon from '../../../assets/images/add_icon.svg';
import closeIcon from '../../../assets/images/close_icon.svg';
import backIcon from '../../../assets/images/back_icon.svg';

import styles from './styles.module.css';
import { IconButton } from '../../ui/IconButton';

export const SearchBlock: React.FC = () => {
  const { t } = useTranslation()
  const [searchText, setSearchText] = useState('')
  const [openedSearch, setSearch] = useState(false)

  function toggleSearch() {
    setSearch(!openedSearch)
  }

  return (
    <div className={styles.searchBlock}>
      {openedSearch
      ? <>
        <IconButton iconLink={backIcon} onClick={toggleSearch} />
        <input 
          placeholder={t('Search')} type="text" 
          onChange={ev => setSearchText(ev.currentTarget.value)} 
          value={searchText} 
        />
        {searchText &&  
          <IconButton iconLink={closeIcon} onClick={() =>  setSearchText('')} className={styles.clearSearchBtn} />
        }
      </>
      : <>
        <IconButton iconLink={searchIcon} onClick={toggleSearch} />
        <h2>{t('Chats')}</h2>
        <IconButton iconLink={addIcon} onClick={() => {}} disabled />
      </>
      }
    </div>
  );
}
