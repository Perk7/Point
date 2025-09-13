import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { PulseLoader } from 'react-spinners';

import useAuthStore from '../../../store/index';

import { SubmitButton } from '../../ui/SubmitButton';
import { MailInput } from '../MailInput';
import { Alert } from '../../ui/Alert';

export const AuthMail: React.FC = () => {
  const [mail, setMail] = useState('');
  const { sendCode, setEmail } = useAuthStore();
  const [loader, setLoader] = useState(false)

  const [error, setError] = useState('');
  const { t } = useTranslation();
  
  function handleSubmit() {
    if (handleDisabledSubmit()) {
      setError('Invalid email');
      return;
    }
    setLoader(true)
    sendCode(mail)
      .then(() => {
        setEmail(mail)
        setLoader(false)
      })
      .catch(err => { 
        setError(err.message)
        setLoader(false)
      })
  };

  function handleDisabledSubmit() {
    return !mail.match(/^.+@\w+\.\w+$/)
  }

  return (
    <>
      <MailInput value={mail} onChange={setMail} disabled={loader} submit={handleSubmit} />
      <Alert success={false} message={t(error)} />
      {loader 
        ? <PulseLoader />
        : <SubmitButton disabled={handleDisabledSubmit()} onClick={handleSubmit}>{t('Log in')}</SubmitButton>
      }
    </>
  );
}
