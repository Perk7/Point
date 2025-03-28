import { useRef, Dispatch, SetStateAction } from 'react';
import { useTranslation } from 'react-i18next';

import { Button } from '../../ui/Button';

import styles from './styles.module.css'

type FileSelectProps = {
  setImageSrc: Dispatch<SetStateAction<string>>
  type: 'Mobile'|'Desktop'
  setError: Dispatch<SetStateAction<string>>
}

export const FileSelect: React.FC<FileSelectProps> = ({ setImageSrc, type, setError }) => {
  const { t } = useTranslation();
  const inputRef = useRef<HTMLInputElement>(null);

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    window.scrollTo({top: 0})
    if (e.target.files && e.target.files.length > 0) {
      if (!e.target.files[0].type.startsWith('image'))
        return

      if (e.target.files[0].size > 1048576*10) {
        setError('Too big image')
        return
      }

      const reader = new FileReader();
      reader.onload = (event) => {
        setImageSrc(event.target?.result as string);
      };
      reader.readAsDataURL(e.target.files[0]);
    }
  };

  function selectFile() {
    const input = inputRef.current as HTMLInputElement;
    input.value = '';
    inputRef.current?.click()
  }

  return (
    <div className={type === 'Mobile' ? styles.mobile : styles.desktop}>
      <input
        type="file"
        accept="image/*"
        onChange={handleFileChange}
        ref={inputRef}
        hidden
      />
      <Button onClick={selectFile}>{t('Set photo')}</Button>
    </div>
  );
}
