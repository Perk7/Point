import { useEffect, useRef, useState } from 'react';
import { Tooltip } from 'react-tooltip';
import { useTranslation } from 'react-i18next';

import styles from './styles.module.css';
import useFriendsStore from '../../../store/friends';
import { friendToolMode } from '../../../types/chats';

type SelectedTooltipProps = {
  name: string,
  email: string,
  mode: friendToolMode,
  clearSearch: () => void
}

const btnLiteral = {
  'add': "Add", 
  'edit': "Save",
  "remove": "Yes"
}

export const SelectedTooltip: React.FC<SelectedTooltipProps> = ({ email, name, mode, clearSearch }) => {
  const { t } = useTranslation()
  const { addFriend, editFriend, removeFriend, updateFriendsList } = useFriendsStore()

  const [editedUsername, setEditedUsername] = useState(name)
  const [title, setTitle] = useState('')
  
  const itemRef = useRef<HTMLLIElement>(null)

  useEffect(() => {
    setEditedUsername(name)
  }, [name])
  
  useEffect(() => {
    switch (mode) {
      case 'add':
        setTitle(`${t('Add')} ${name} ${t('with username')}:`)
        break;
      case "edit":
        setTitle(`${t('Edit')} ${name}:`)
        break;
      case 'remove':
        setTitle(`${t('Remove')} ${name} ${t('from selected')}?`)
        break;
    }
  }, [name, mode])

  function handleApply(mode: friendToolMode) {
    let promise;
    switch (mode) {
      case 'add':
        promise = addFriend({ email, username: editedUsername })
        break;
      case 'edit':
        promise = editFriend({ email, username: editedUsername })
        break;
      case 'remove':
        promise = removeFriend(email)
        break;
    }

    promise.then(() => {
      if (itemRef) itemRef.current?.click() 
      return updateFriendsList()
    })
    .then(() => { clearSearch() })
  }

  return (<>
    <Tooltip
      id='tooltipUser' openOnClick 
      clickable place='bottom-start' 
      offset={15} wrapper='div'
      className={styles.tooltip}
      noArrow
    >
      <span>{title}</span>
      {mode !== 'remove' && 
        <input 
            type="text" value={editedUsername} maxLength={20} 
            onChange={event => setEditedUsername(event.currentTarget.value)} 
        />
      }
      <button 
          disabled={editedUsername.length < 3} 
          onClick={() => handleApply(mode)}
      >{t(btnLiteral[mode])}</button>
    </Tooltip>
  </>);
}
