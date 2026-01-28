import { useTranslation } from 'react-i18next';
import React from 'react';

import styles from './styles.module.css';
import useMainStore from '../../../store/main';

type SwitchLanguageProps = {
  propStyles?: string
}

export const SwitchLanguage: React.FC<SwitchLanguageProps> = ({ propStyles = '' }) => {
  const { setLanguage } = useMainStore()
  const { i18n } = useTranslation();
  
  const toggleLanguage = () => {
    const newLang = i18n.language === 'en' ? 'ru' : 'en';
    setLanguage(newLang)
    i18n.changeLanguage(newLang);
  };

  return (
    <button 
      onClick={toggleLanguage}
      className={`${styles.switchButton} ${propStyles}`}
    >
      <span className={styles.lang}>ENG</span>
      <span className={styles.lang}>РУС</span>
      <span className={`${styles.togglerCircle} ${i18n.language === 'ru' && styles.right}`}></span>
    </button>
  );
};