import { MouseEvent, useRef } from 'react';
import { useNavigate } from 'react-router';

import { friendItem, friendToolMode } from '../../../types/chats';

import useAuthStore from '../../../store/auth';
import useMainStore from '../../../store/main';
import useChatsStore from '../../../store/chats';

import addIcon from '../../../assets/images/add_icon.svg';
import editIcon from '../../../assets/images/edit_icon.svg';
import deleteIcon from '../../../assets/images/bin_icon.svg';

import { Avatar } from '../../ui/Avatar';

import styles from './styles.module.css';
import { hasCommonChat } from '../../../utils/chatGetters';

type UserItemProps = {
  name: string,
  email: string,
  avatar?: string,
  lastVisited?: string,
  friend?: boolean,
  setMode: (value: friendToolMode) => void,
  setUser: (value: friendItem) => void
}

export const UserItem: React.FC<UserItemProps> = ({ 
  name, email, avatar, setUser, setMode, lastVisited='', friend=false 
}) => {                     
  const navigate = useNavigate()
  const { selectUserChat, selectedChat, selectChat, chatList, selectedUserChat } = useChatsStore()
  const { selectNavPage } = useMainStore()
  const { email: ownEmail } = useAuthStore()
  const itemRef = useRef<HTMLLIElement>(null)
  
  function handleClick(mode: friendToolMode, event: MouseEvent) {
    event.stopPropagation()
    setMode(mode); 
    setUser({username: name, email})
  }

  function handleSelect() {
    const commonChat = hasCommonChat(email, chatList)
    
    navigate('/#chat')
    if (commonChat) {
      selectChat(commonChat)
      selectNavPage('chat')
      return
    }

    selectUserChat({
      createdAt: 1,
      members: [
        { 
          username: name,
          email,
          avatar
        },
        {
          username: '',
          email: ownEmail
        }
      ]
    })
    selectChat(undefined)
    selectNavPage('chat')
  }

  function checkIsSelected() {
    const commonChat = hasCommonChat(email, chatList)

    if (commonChat) 
      return selectedChat?._id === commonChat

    return selectedUserChat?.members[0].email === email
  }

  return (
    <li ref={itemRef} className={`${styles.item} ${checkIsSelected() ? styles.itemSelected : ''}`} onClick={handleSelect}>
      <div className={styles.infoBlock}>
        <Avatar avatar={avatar} />
        {lastVisited 
          ? <div className={styles.chatItemContent}>
              <h3>{name}</h3>
              <span>{lastVisited}</span>
            </div>
          : <h3>{name}</h3>
        }
      </div>
      <div className={styles.btnBlock}>
        {friend
        ? <> 
          <button 
            onClick={handleClick.bind({}, 'edit')} 
            data-tooltip-id='tooltipUser'
          ><img src={editIcon} alt="Edit" /></button>
          <button 
            onClick={handleClick.bind({}, 'remove')} 
            data-tooltip-id='tooltipUser'
          ><img src={deleteIcon} alt="Delete" /></button>
        </> 
        : <button 
            onClick={handleClick.bind({}, 'add')} 
            data-tooltip-id='tooltipUser'
          ><img src={addIcon} alt="Add" /></button>
        }
      </div>
    </li>
  );
}
