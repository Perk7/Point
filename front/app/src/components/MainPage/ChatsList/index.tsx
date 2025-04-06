import { useTranslation } from 'react-i18next';
import { useState } from 'react';

import searchIcon from '../../../assets/images/search_icon.svg';
import addIcon from '../../../assets/images/add_icon.svg';
import closeIcon from '../../../assets/images/close_icon.svg';
import backIcon from '../../../assets/images/back_icon.svg';
import defaultAvatar from '../../../assets/images/default_avatar.svg';

import styles from './styles.module.css';

export const ChatsList: React.FC = () => {
  const { t } = useTranslation()
  const [searchText, setSearchText] = useState('')
  const [openedSearch, setSearch] = useState(false)

  function toggleSearch() {
    setSearch(!openedSearch)
  }

  return (
    <div className={styles.chatsBlock}>
      <div className={styles.searchBlock}>
        {openedSearch
        ? <>
          <button onClick={toggleSearch}><img src={backIcon} alt="Back" /></button>
          <input 
            placeholder={t('Search')} type="text" 
            onChange={ev => setSearchText(ev.currentTarget.value)} 
            value={searchText} 
          />
          {searchText &&  
            <button className={styles.clearSearchBtn} onClick={() =>  setSearchText('')}>
              <img src={closeIcon} alt="Clear" />
            </button>
          }
        </>
        : <>
          <button onClick={toggleSearch}><img src={searchIcon} alt="Search chat" /></button>
          <h2>{t('Chats')}</h2>
          <button><img src={addIcon} alt="Add chat" /></button>
        </>
        }
        
      </div>
      <ul className={styles.chatsList}>
        <li className={styles.active}>
          <img src={defaultAvatar} alt="Avatar" />
          <div className={styles.chatItemContent}>
            <h3>User_1</h3>
            <span>Hello, whas'up?</span>
          </div>
          <div className={styles.chatItemStatus}></div>
        </li>
        <li>
          <img src={defaultAvatar} alt="Avatar" />
          <div className={styles.chatItemContent}>
            <h3>User_2</h3>
            <span className={styles.special}>Photo</span>
          </div>
          <div className={styles.chatItemStatus}></div>
        </li>
      </ul>
    </div>
  );
}
