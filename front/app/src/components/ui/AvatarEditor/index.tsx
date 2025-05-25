import { Dispatch, SetStateAction } from 'react';
import { Avatar } from '../Avatar';
import { Button } from '../Button';
import { ChatAvatarSelect } from '../ChatAvatarSelect';

import defaultAvatar from '../../../assets/images/default_avatar.svg'

import styles from './styles.module.css';

type AvatarEditorProps = {
  avatarUrl: string;
  removeAvatar: () => void;
  setAvatarSrc: Dispatch<SetStateAction<string>>
};

export const AvatarEditor: React.FC<AvatarEditorProps> = ({ avatarUrl, removeAvatar, setAvatarSrc }) => {
  return (
    <div className={styles.avatarBlock}>
      <Avatar avatar={avatarUrl} />
      <Button 
        disabled={['', defaultAvatar].includes(avatarUrl)}
        className={styles.avatarBtn} 
        onClick={removeAvatar}
      >❌</Button>
      <ChatAvatarSelect setImageSrc={setAvatarSrc} />
    </div>
  );
};