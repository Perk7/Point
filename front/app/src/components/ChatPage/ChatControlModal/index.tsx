import { useState, useEffect } from 'react';
import { IconButton } from '../../ui/IconButton';
import { useTranslation } from 'react-i18next';

import closeIcon from '../../../assets/images/close_icon.svg'
import addIcon from '../../../assets/images/add_icon.svg'
import defaultAvatar from '../../../assets/images/default_avatar.svg'

import { getChatName } from '../../../utils/chatGetters';

import useAuthStore from '../../../store/auth';
import useMainStore from '../../../store/main';
import useChatsStore from '../../../store/chats';
import useFriendsStore from '../../../store/friends';

import { ImagePicker } from '../../ui/ImagePicker';
import { Button } from '../../ui/Button';
import { Alert } from '../../ui/Alert';
import { Avatar } from '../../ui/Avatar';
import { SubmitButton } from '../../ui/SubmitButton';

import { getValidFriendName } from '../../../utils/friendsCheck';
import { friendItem, UpdatingChat } from '../../../types/chats';

import styles from './styles.module.css';
import { PulseLoader } from 'react-spinners';
import { AvatarEditor } from '../../ui/AvatarEditor';

type modalStatusType = 'members'|'leave'|'delete'|'edit'

type ChatControlModalProps = {
  onClose: () => void;
  status: modalStatusType
}

export const ChatControlModal: React.FC<ChatControlModalProps> = ({ onClose, status }) => {
  const { email } = useAuthStore()
  const { selectNavPage, setAvatar, getAvatar, avatar } = useMainStore()
  const { selectedChat, editChat, deleteChat, leaveChat } = useChatsStore()
  const { friends } = useFriendsStore()
  const { t } = useTranslation()

  const [name, setName] = useState(getChatName(selectedChat, email, friends))
  const [avatarSrc, setAvatarSrc] = useState<string>('')
  const [avatarUrl, setAvatarUrl] = useState<string>('')
  const [avatarCleared, clearAvatar] = useState(false)
  
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    clearAvatar(false)
    const blobAvatar = getAvatar()
    if (!blobAvatar) {
      setAvatarUrl('')
      return
    }
    setAvatarUrl(URL.createObjectURL(blobAvatar));
  }, [avatar])

  function saveChanges() {
    const updatingChat: UpdatingChat = {
      ...selectedChat,
      avatar: avatarCleared ? 'clear' : selectedChat?.avatar,
      members: selectedChat?.members.map(user => user.email) || []
    }

    updatingChat.name = name

    setLoading(true)
    editChat(updatingChat, getAvatar())
      .then(() => { 
        setAvatar(null);
        onClose();
      })
      .catch(() => { setError('Error updating chat') })
      .finally(() => setLoading(false))
  }

  function leaveGroup() {
    const newMembers = selectedChat?.members.map(user => user.email) || []
    const updatingChat: UpdatingChat = {
      ...selectedChat,
      members: newMembers
    }

    leaveChat(updatingChat)
      .then(() => { onClose(); selectNavPage('chats') })
      .catch(() => { setError('Error leaving chat') })
  }

  function deleteGroup() {
    deleteChat(selectedChat?._id || '')
      .then(() => { selectNavPage('chats') })
      .catch(() => { setError('Error deleting chat') })
  }

  function controlMember(email: string, type: 'add'|'remove') {
    const updatingChat: UpdatingChat = {
      ...selectedChat,
      members: selectedChat?.members.map(user => user.email) || []
    }

    if (type === 'add')
      updatingChat.members.push(email)
    else
      updatingChat.members = updatingChat.members.filter(mail => mail !== email)

    editChat(updatingChat)
      .catch(() => { setError(`Error ${type === 'add' ? 'adding' : 'removing'} user`) })
  }

  const statusVariants = {
    'members': getMembers(),
    'edit': <>
      <AvatarEditor 
          avatarUrl={avatarCleared ? defaultAvatar : (avatarUrl || selectedChat?.avatar || defaultAvatar)} 
          removeAvatar={() => {setAvatarUrl(''); clearAvatar(true)}} 
          setAvatarSrc={setAvatarSrc}
      />
      <input type="text" value={name} onChange={ev => setName(ev.currentTarget.value)} />
      {loading 
        ? <PulseLoader color='#FFF' />
        : <SubmitButton onClick={saveChanges}>{t('Save')}</SubmitButton>
      }
    </>,
    'delete': <>
      <div className={styles.modalLabel}>{t("Delete the chat?")}</div>
      <Button onClick={deleteGroup}>{t("Yes")}</Button>
    </>,
    'leave': <>
      <div className={styles.modalLabel}>{t("Leave the group?")}</div>
      <Button onClick={leaveGroup}>{t("Yes")}</Button>
    </>
  }

  function getMembers() {
    const chatMembers = selectedChat?.members || []
    const availableFriends = friends.filter(user => 
      !chatMembers.map(usr => usr.email).includes(user.email)
    )

    return <>
      <ul className={styles.memberList}>
        {chatMembers.map(user => getMemberItem(user, 'member'))}
      </ul>
      {(!!availableFriends.length && email === selectedChat?.admin) && <>
        <div>{t('Add members')}:</div>
        <ul className={styles.memberList}>
          {availableFriends.map(user => getMemberItem(user, 'friend'))}
        </ul>
      </>}
    </>
  }

  function getMemberItem(user: friendItem, type: 'member'|'friend') {
    return (
      <li>
        <div>
          <Avatar avatar={user.avatar} />
          <div>{user.email === email 
              ? t("Me") 
              : getValidFriendName(user.email, user.username, friends)
          }</div>
        </div>
        {email === selectedChat?.admin && (
          type === 'member' 
            ? user.email !== email && <Button onClick={controlMember.bind(null, user.email, 'remove')}>❌</Button>
            : <Button onClick={controlMember.bind(null, user.email, 'add')}><img src={addIcon} /></Button>
        )}
      </li>
    )
  }
  
  return (
    <div className={styles.modalWrapper}>
      <div className={styles.modalContainer}>

        <div className={styles.modalHeader}>
          <div>{getChatName(selectedChat, email, friends)}</div>
          <IconButton className={styles.modalCloseBtn} onClick={onClose} iconLink={closeIcon} />
        </div>

        {statusVariants[status]}
        {error && <Alert message={t(error)} success={false} />}
      </div>
      {avatarSrc && <ImagePicker imageSrc={avatarSrc} setImageSrc={setAvatarSrc} />}
    </div>
  );
}
