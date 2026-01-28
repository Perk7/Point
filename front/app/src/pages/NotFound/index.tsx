import { useEffect } from 'react';
import { useNavigate } from 'react-router';
import { useTranslation } from 'react-i18next';

import useAuthStore from '../../store/auth';

import styles from '../../global_styles/innerPages.module.css';

export default function NotFound() {
  const { email, verifyToken } = useAuthStore()
  const { t } = useTranslation()
  const navigate = useNavigate()

  useEffect(() => {
    verifyToken(email)
      .catch(() => { navigate('/auth') })
  }, [])
  
  return (
    <div className={styles.page}>
      <h1>404: {t('Not found')}</h1>
    </div>
  );
};