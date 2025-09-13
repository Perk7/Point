import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from "react-router";

import useAuthStore from '../../../store/index';

import { Alert } from '../../ui/Alert';
import { CodeInput } from '../CodeInput';
import { ConfirmCode } from '../ConfirmCode';
import { StringButton } from '../../ui/StringButton';

import styles from './styles.module.css';
import { PulseLoader } from 'react-spinners';

export const AuthCode: React.FC = () => {
  const { email, setEmail, checkCode, sendCode, clearCode } = useAuthStore();
  const [loader, setLoader] = useState(false)
  const [error, setError] = useState('');
  const [code, setCode] = useState('');
  const { t } = useTranslation();
  const navigate = useNavigate();
  
  function changeMail() {
    setEmail('')
    setCode('')
    clearCode()
  }

  function confirmCode() {
    try {
      checkCode(email, code)
        .then(type => {
          const url = (type === 'registration') ? '/registration' : '/'
          setTimeout(() => navigate(url), 0)
          setTimeout(() => {
            setCode('')
            clearCode()
          }, 0)
        })
        .catch(err => { setError(err.message) })
    } catch(e) {
      console.log(e + '\nPoint: Forbidden')
    }
  }

  function codeRequest() {
    setLoader(true)
    sendCode(email)
      .then(() => setLoader(false))
      .catch(() => { setError('Server error') })
  }

  return (
    <>
      <div className={styles.sentInfo}>{error 
        ? <Alert success={false} message={t(error)} />
        : t('Sent code')
      }</div>
      <CodeInput value={code} onChange={setCode} submit={confirmCode} />
      {loader 
        ? <PulseLoader cssOverride={{margin: "2rem 0 1rem"}} />
        : <ConfirmCode submitHandler={confirmCode} resendHandler={codeRequest} disabled={code.length !== 6} />
      }
      <div className={styles.changeMailBlock}>
        <div>{email}</div>
        <StringButton onClick={changeMail}>{t('Change mail')}</StringButton>
      </div>
    </>
  );
}
