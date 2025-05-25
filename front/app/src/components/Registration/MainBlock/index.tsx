import { useTranslation } from 'react-i18next';
import { useState } from 'react';

import { MainTitle } from '../../ui/MainTitle';
import { SubMainTitle } from '../../ui/SubMainTitle';
import { Control } from '../Control';
import { ImagePicker } from '../../ui/ImagePicker';

import styles from './styles.module.css';

export const MainBlock: React.FC = () => {
  const { t } = useTranslation() 
  const [imageSrc, setImageSrc] = useState('');

  return (
    <div className={styles.mainBlock}>
      <MainTitle>Point</MainTitle>
      <SubMainTitle>{t('Registration')}</SubMainTitle>
      <Control setImageSrc={setImageSrc} />
      
      {imageSrc && <ImagePicker global imageSrc={imageSrc} setImageSrc={setImageSrc} />}
    </div>
  );
}
