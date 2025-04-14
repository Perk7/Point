import { useRef, Dispatch, SetStateAction, useState } from 'react';
import { useTranslation } from 'react-i18next';
import imageCompression from 'browser-image-compression';

import { Button } from '../../ui/Button';

import styles from './styles.module.css'
import { PulseLoader } from 'react-spinners';

type FileSelectProps = {
  setImageSrc: Dispatch<SetStateAction<string>>
  type: 'Mobile'|'Desktop'
  setError: Dispatch<SetStateAction<string>>
}

export const FileSelect: React.FC<FileSelectProps> = ({ setImageSrc, type, setError }) => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null);

  async function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    window.scrollTo({top: 0})
    if (e.target.files && e.target.files.length > 0) {
      if (!e.target.files[0].type.startsWith('image'))
        return

      if (e.target.files[0].size > 1048576*10) {
        setError('Too big image')
        return
      }
      
      const options = {
        maxSizeMB: 0.05,
        useWebWorker: true
      }

      setLoading(true)
      imageCompression(e.target.files[0], options)
        .then(compressedFile => { 
          if (compressedFile) {
            const reader = new FileReader();
            reader.onload = (event) => {
              setImageSrc(event.target?.result as string);
            };
            reader.readAsDataURL(compressedFile);
          }
        })
        .catch(() => { setError('File error') })
        .finally(() => { setLoading(false) })
    }
  };

  function selectFile() {
    const input = inputRef.current as HTMLInputElement;
    input.value = '';
    inputRef.current?.click()
  }

  return (
    <div className={type === 'Mobile' ? styles.mobile : styles.desktop}>
      {loading ? <PulseLoader /> : <>
        <input
          type="file"
          accept="image/*"
          onChange={handleFileChange}
          ref={inputRef}
          hidden
        />
        <Button onClick={selectFile}>{t('Set photo')}</Button>
      </>}
    </div>
  );
}
