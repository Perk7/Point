import { useTranslation } from 'react-i18next';

import useAuthStore from '../../../store/index';

import { MainTitle } from '../../ui/MainTitle';
import { SubMainTitle } from '../../ui/SubMainTitle';
import { AuthCode } from '../AuthCode';
import { AuthMail } from '../AuthMail';

import styles from './styles.module.css';

export const MainBlock: React.FC = () => {
  const { codeSent } = useAuthStore();
  const { t } = useTranslation();

  return (
    <div className={styles.mainBlock}>
      <MainTitle>Point</MainTitle>
      <SubMainTitle>{t('Authorization')}</SubMainTitle>
      {codeSent ? <AuthCode /> : <AuthMail />}
    </div>
  );
}
