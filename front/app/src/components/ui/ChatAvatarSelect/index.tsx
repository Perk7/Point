import { useRef, Dispatch, SetStateAction, useState } from 'react';
import { PulseLoader } from 'react-spinners';
import imageCompression from 'browser-image-compression';

import editIcon from '../../../assets/images/edit_icon.svg'

import { Button } from '../Button';

import styles from './styles.module.css'

type ChatAvatarSelectProps = {
  setImageSrc: Dispatch<SetStateAction<string>>
}

export const ChatAvatarSelect: React.FC<ChatAvatarSelectProps> = ({ setImageSrc }) => {
  const [loading, setLoading] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null);

  async function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    window.scrollTo({top: 0})
    if (e.target.files && e.target.files.length > 0) {
      if (!e.target.files[0].type.startsWith('image'))
        return

      if (e.target.files[0].size > 1048576*10) {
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
        .catch(() => {  })
        .finally(() => { setLoading(false) })
    }
  };

  function selectFile() {
    const input = inputRef.current as HTMLInputElement;
    input.value = '';
    inputRef.current?.click()
  }

  return (
    <div className={styles.avatarSelectBlock}>
      {loading ? <PulseLoader color='#FFF' /> : <>
        <input
          type="file"
          accept="image/*"
          onChange={handleFileChange}
          ref={inputRef}
          hidden
        />
        <Button className={styles.avatarBtn} onClick={selectFile}>
          <img src={editIcon} alt="" />
        </Button>
      </>}
    </div>
  );
}
