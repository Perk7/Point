import { useState } from 'react';

import defaultAvatar from '../../../assets/images/default_avatar.svg';

import styles from './styles.module.css';

type AvatarProps = {
  avatar?: string
};

export const Avatar: React.FC<AvatarProps> = ({ avatar }) => {
  const [loaded, setLoaded] = useState(false)

  return (<>
    {!loaded && <img className={styles.avatarImg} src={defaultAvatar} alt="Avatar" />}
    <img 
        className={styles.avatarImg} src={avatar || defaultAvatar} 
        alt="Avatar" onLoad={() => {setLoaded(true)}} hidden={!loaded} 
    />
  </>);
};