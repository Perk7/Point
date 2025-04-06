import { useEffect } from 'react';
import { useNavigate } from 'react-router';

import useAuthStore from '../../store';

import styles from './styles.module.css';
import { NavBar } from '../../components/MainPage/NavBar';
import { ChatsList } from '../../components/MainPage/ChatsList';
import { ChatPage } from '../../components/MainPage/ChatPage';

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
      <NavBar />
      <ChatsList />
      <ChatPage />
    </div>
  );
};