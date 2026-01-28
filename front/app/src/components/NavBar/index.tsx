import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router';

import tasksIcon from '../../assets/images/tasks_icon.svg';
import profileIcon from '../../assets/images/profile_icon.svg';
import chatsIcon from '../../assets/images/chats_icon.svg';

import styles from './styles.module.css';
import useMainStore from '../../store/main';

const navItems = [
  {
    icon: profileIcon,
    title: 'Profile',
    link: ['profile']
  },
  {
    icon: chatsIcon,
    title: 'Chats',
    link: ['chats', 'chat-tasks', 'chat']
  },
  {
    icon: tasksIcon,
    title: 'Tasks',
    link: ['tasks']
  }
]

export const NavBar: React.FC = () => {
  const { selectNavPage, selectedNavPage } = useMainStore()
  const navigate = useNavigate()
  const { t } = useTranslation()

  return (
    <nav className={styles.navBlock}>
      <ul>
        {navItems.map(item => (
          <li 
            key={item.title}
            className={item.link.includes(selectedNavPage) ? styles.active : ''} 
            onClick={() => { selectNavPage(item.link[0]); navigate(`/#${item.link[0]}`)}}
          >
            <img src={item.icon} alt={`${item.link}Icon`} />
            <span>{t(item.title)}</span>
          </li>
        ))}
      </ul>
    </nav>
  );
}