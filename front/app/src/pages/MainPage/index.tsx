import { useEffect } from 'react';
import { useNavigate } from 'react-router';

import useAuthStore from '../../store';

import { Button } from '../../components/ui/Button';

import styles from '../../global_styles/innerPages.module.css';

export default function MainPage() {
  const { email, setEmail, verifyToken, logOut } = useAuthStore()
  const navigate = useNavigate()

  useEffect(() => {
    verifyToken(email)
      .catch(() => { navigate('/auth') })
  }, [])

  function handleLogOut() {
    logOut()
      .then(() => { setEmail(''); setTimeout(() => navigate('/auth'), 0)})
      .catch(err => { console.log(err.msg) })
  }

  return (
    <div className={styles.page}>
      <h1>Main page</h1>
      <Button onClick={handleLogOut}>Log out</Button>
    </div>
  );
};