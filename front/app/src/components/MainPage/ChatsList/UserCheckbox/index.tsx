import { useRef } from 'react';

import checkboxIcon from '../../../../assets/images/checkbox_icon.svg';

import { Avatar } from '../../../ui/Avatar';

import styles from './styles.module.css';

type UserCheckboxProps = {
  name: string,
  email: string,
  avatar?: string,
  lastVisited?: string,
  friend?: boolean,
  select: (value: string) => void,
  isSelected: boolean
}

export const UserCheckbox: React.FC<UserCheckboxProps> = ({ 
  name, email, avatar, lastVisited='', select, isSelected
}) => {                     

  const itemRef = useRef<HTMLLIElement>(null)

  function handleSelect() {
    select(email)
  }

  return (
    <li ref={itemRef} className={styles.item}>
      <div className={styles.infoBlock}>
        <Avatar avatar={avatar} />
        {lastVisited 
          ? <div className={styles.chatItemContent}>
              <h3>{name}</h3>
              <span>{lastVisited}</span>
            </div>
          : <h3>{name}</h3>
        }
      </div>
      <button className={isSelected ? styles.checked : ''} onClick={handleSelect}>
          <img src={checkboxIcon} alt="checkbox" />
      </button>
    </li>
  );
}
