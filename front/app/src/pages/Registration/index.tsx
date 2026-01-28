import { useNavigate } from 'react-router-dom';
import { useEffect } from 'react';
import useAuthStore from '../../store/auth';

import { MainBlock } from '../../components/Registration/MainBlock';
import { SwitchLanguage } from '../../components/ui/SwitchLanguage';

import styles from '../../global_styles/innerPages.module.css';

export default function Registration() {
  const { email, verifyRegistartionToken, setEmail } = useAuthStore()
  const navigate = useNavigate()

  useEffect(() => {
    verifyRegistartionToken(email)
      .catch(() => { 
        setEmail('')
        setTimeout(() => navigate('/'), 0) 
      })
  }, [])

  return (
    <div className={styles.page}>
      <SwitchLanguage propStyles={styles.switchLangPosition} />
      <MainBlock />
    </div>
  );
};