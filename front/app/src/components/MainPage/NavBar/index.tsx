import { useTranslation } from 'react-i18next';

import tasksIcon from '../../../assets/images/tasks_icon.svg';
import calendarIcon from '../../../assets/images/calendar_icon.svg';
import profileIcon from '../../../assets/images/profile_icon.svg';
import chatsIcon from '../../../assets/images/chats_icon.svg';

import styles from './styles.module.css';

export const NavBar: React.FC = () => {
  const { t } = useTranslation()

  return (
    <nav className={styles.navBlock}>
      <ul>
        <li>
          <img src={profileIcon} alt="profileIcon" />
          <span>{t('Profile')}</span>
        </li>
        <li className={styles.active}>
          <img src={chatsIcon} alt="chatsIcon" />
          <span>{t('Chats')}</span>
        </li>
        <li>
          <img src={tasksIcon} alt="tasksIcon" />
          <span>{t('Tasks')}</span>
        </li>
        <li>
          <img src={calendarIcon} alt="calendarIcon" />
          <span>{t('Calendar')}</span>
        </li>
      </ul>
    </nav>
  );
}
