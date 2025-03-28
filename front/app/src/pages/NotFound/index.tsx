import { useEffect } from 'react';
import { useNavigate } from 'react-router';

import styles from '../../global_styles/innerPages.module.css';
import useAuthStore from '../../store';

export default function NotFound() {
  const { email, verifyToken } = useAuthStore()
  const navigate = useNavigate()

  useEffect(() => {
    verifyToken(email)
      .catch(() => { navigate('/auth') })
  }, [])
  
  return (
    <div className={styles.page}>
      <h1>404: Not found</h1>
    </div>
  );
};