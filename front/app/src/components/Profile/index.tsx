import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router';
import { useTranslation } from 'react-i18next';
import { PulseLoader } from 'react-spinners';

import closeIcon from '../../assets/images/close_icon_dark.svg'
import doneIcon from '../../assets/images/done_icon_dark.svg'
import defaultAvatar from '../../assets/images/default_avatar.svg'

import { SwitchLanguage } from '../ui/SwitchLanguage';
import { AvatarEditor } from '../ui/AvatarEditor';
import { TextInput } from '../ui/TextInput';
import { SubmitButton } from '../ui/SubmitButton';
import { IconButton } from '../ui/IconButton';

import useAuthStore from '../../store/auth';
import useMainStore from '../../store/main';
import useFriendsStore from '../../store/friends';

import styles from './styles.module.css'
import { Alert } from '../ui/Alert';
import { ImagePicker } from '../ui/ImagePicker';

export const Profile: React.FC = () => {
  const { setEmail, logOut, email } = useAuthStore()
  const { getMe } = useFriendsStore()
  const { selectedNavPage, getAvatar, avatar, setAvatar, editAccount } = useMainStore()
  const navigate = useNavigate()
  const { t } = useTranslation()

  const [avatarSrc, setAvatarSrc] = useState('')
  const [avatarUrl, setAvatarUrl] = useState<string>('')
  const [avatarCleared, clearAvatar] = useState(false)
  const [myAvatar, setMyAvatar] = useState('')

  const [username, setUsername] = useState('')
  const [editableUsername, setEditableUsername] = useState('')

  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [logoutModal, setLogoutModal] = useState(false)

  useEffect(() => {
    updateUserInfo()
  }, [email, selectedNavPage])

  useEffect(() => {
    clearAvatar(false)
    const blobAvatar = getAvatar()
    if (!blobAvatar) {
      setAvatarUrl('')
      return
    }
    setAvatarUrl(URL.createObjectURL(blobAvatar));
  }, [avatar])

  function updateUserInfo() {
    setLoading(true)
    setAvatar(null)
    getMe()
      .then(user => { 
        setError(''); 
        setMyAvatar(user.avatar || '')
        setUsername(user.username); 
        setEditableUsername(user.username) 
      })
      .catch(() => setError('Error loading profile'))
      .finally(() => setLoading(false))
  }
  
  function saveChanges() {
    setError(''); 
    setLoading(true)
    editAccount(email, editableUsername, getAvatar(), avatarCleared, username !== editableUsername)
      .then(() => { updateUserInfo() })
      .catch(msg => { setError(msg.message) })
      .finally(() => setLoading(false))
  }

  function handleLogOut() {
    logOut()
      .then(() => { setError(''); setEmail(''); setTimeout(() => navigate('/auth'), 0)})
      .catch(err => { console.log(err.msg) })
  }

  return (
    <div className={styles.profileBlock}>
      <div className={styles.header}>
        <h1>{t('Profile')}</h1>
        <SwitchLanguage />
      </div>
      <div className={styles.lightBoard}>
        {avatarSrc && <ImagePicker imageSrc={avatarSrc} setImageSrc={setAvatarSrc} />}
        <div className={styles.avatarEditorWrapper}>
          <AvatarEditor 
            avatarUrl={avatarCleared ? defaultAvatar : (avatarUrl || myAvatar)} 
            removeAvatar={() => {setAvatarUrl(''); clearAvatar(true)}} 
            setAvatarSrc={setAvatarSrc}
          />
        </div>
        <div className={styles.usernameBlock}>
          {error 
            ? <Alert success={false} message={t(error)} />
            : email
          }
        </div>
        <div className={styles.usernameBlock}>
          {loading 
            ? <PulseLoader color='#000' /> 
            : <TextInput value={editableUsername} onChange={newName => { setEditableUsername(newName) }} />
          }
        </div>
        <div className={styles.usernameBlock}>
          <SubmitButton 
            disabled={!(
              (username !== editableUsername && 
              editableUsername.length < 20 && editableUsername.length > 2) ||
              avatarCleared || avatarUrl
            )} 
            onClick={saveChanges}
          >
            {t('Save')}
          </SubmitButton>
        </div>
        <div className={styles.usernameBlock}>
          {logoutModal 
            ? <div className={styles.modalBlock}>
                <h3>{t('Log out of account?')}</h3>
                <div>
                  <IconButton dark iconLink={doneIcon} onClick={handleLogOut} />
                  <IconButton dark iconLink={closeIcon} onClick={() => setLogoutModal(false)} />
                </div>
              </div>  
            : <SubmitButton onClick={() => setLogoutModal(true)} className={styles.logoutBlock}>
                {t('Log out')}
              </SubmitButton>
          }
        </div>
      </div>
    </div>
  );
};