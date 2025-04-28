import { useState } from 'react';

import defaultAvatar from '../../../assets/images/default_avatar.svg';

import styles from './styles.module.css';

type AvatarProps = {
  avatar?: string;
  className?: string;
};

export const Avatar: React.FC<AvatarProps> = ({ avatar, className='' }) => {
  const [loaded, setLoaded] = useState(false)

  return (<>
    {!loaded && <img className={`${styles.avatarImg} ${className}`} src={defaultAvatar} alt="Avatar" />}
    <img 
        className={`${styles.avatarImg} ${className}`} src={avatar || defaultAvatar} 
        alt="Avatar" onLoad={() => {setLoaded(true)}} hidden={!loaded} 
    />
  </>);
};