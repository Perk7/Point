import { useEffect } from 'react';
import { useNavigate } from 'react-router';

import useAuthStore from '../../store/auth';

import { MainBlock } from '../../components/Login/MainBlock';
import { SwitchLanguage } from '../../components/ui/SwitchLanguage';

import styles from '../../global_styles/innerPages.module.css';

export default function Login() {
  const { email, verifyRegistartionToken, verifyToken } = useAuthStore()
  const navigate = useNavigate()

  useEffect(() => {
    verifyToken(email)
      .then(() => { navigate('/') })
      .catch(() => console.log('Not authenticated'))
    verifyRegistartionToken(email)
      .then(() => { navigate('/registration') })
      .catch(() => console.log('Allowed'))
  }, [])

    return (
      <div className={styles.page}>
        <SwitchLanguage propStyles={styles.switchLangPosition} />
        <MainBlock />
      </div>
    );
};