import { useState, Dispatch, SetStateAction, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { PulseLoader } from 'react-spinners';

import useAuthStore from '../../../store/auth';
import useMainStore from '../../../store/main';

import { Alert } from '../../ui/Alert';
import { Button } from '../../ui/Button';
import { TextInput } from '../../ui/TextInput';
import { FileSelect } from '../FileSelect';

import defaultAvatar from '../../../assets/images/default_avatar.svg';
import styles from './styles.module.css';

type ControlProps = {
  setImageSrc: Dispatch<SetStateAction<string>>
}

export const Control: React.FC<ControlProps> = ({ setImageSrc }) => {
  const { email, registrate } = useAuthStore()
  const { avatar, getAvatar, setAvatar } = useMainStore()
  const [avatarUrl, setAvatarUrl] = useState('')
  const [nick, setNick] = useState('');
  const [error, setError] = useState('')
  const [loader, setLoader] = useState(false)

  const { t } = useTranslation();
  const navigate = useNavigate();

  useEffect(() => {
    const blobAvatar = getAvatar()
    if (!blobAvatar) {
      setAvatarUrl('')
      return
    }
    setAvatarUrl(URL.createObjectURL(blobAvatar));
  }, [avatar])

  function createAccount() {
    setLoader(true)
    registrate(email, nick, getAvatar())
      .then(() => { 
        setTimeout(() => navigate('/'), 0)
        setAvatar(null)
        setLoader(false)
      })
      .catch(err => {
        if (err.message === 'Dublicate')
          setError('Nick exist')
        if (err.message === 'Unauthorized')
          navigate('/auth')
        if (err.message === 'Server error')
          setError('Server error')
        setLoader(false)
      })
  }

  function resetImage() {
    setAvatar(null)
    setError('')
  }

  function handleSetNick(value: string) {
    if (value.match(/^[A-Za-zА-Яа-яЁё0-9_-]+$/gi) || !value)
      setNick(value)
  }

  return (
    <div className={styles.contentBlock}>
        <div className={styles.avatarBlock}>
          <img 
              src={avatarUrl || defaultAvatar} 
              alt="Avatar" 
              className={styles.avatar}
          />
          {avatarUrl && <Button className={styles.resetBtn} onClick={resetImage}>❌</Button>}
        </div>
        <div className={styles.controlBlock}>
          <FileSelect setImageSrc={setImageSrc} type='Mobile' setError={setError} />
          <Alert success={false} message={t(error)} />
          <TextInput 
            placeholder={t('Enter nickname')}
            value={nick} 
            onChange={handleSetNick}
            maxLength={15}  
          />
          {loader 
            ? <div className={styles.loaderBlock}><PulseLoader /></div>
            : <div className={styles.btnsBlock}>
                <FileSelect setImageSrc={setImageSrc} type='Desktop' setError={setError} />
                <Button disabled={nick.length <= 2} onClick={createAccount}>{t('Continue')}</Button>
                </div>
          }
        </div>
    </div>
  );
}
