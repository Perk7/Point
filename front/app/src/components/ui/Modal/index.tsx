import { ReactNode } from 'react';

import styles from './styles.module.css';

type ModalProps = {
  children: ReactNode;
  global?: boolean
};

export const Modal: React.FC<ModalProps> = ({ children, global=false }) => {
  return (
    <div className={`${styles.modalOverlay} ${global ? styles.globalOverlay : ''}`}>
      <aside className={styles.modalBody}>
        {children}
      </aside>
    </div>
  );
};