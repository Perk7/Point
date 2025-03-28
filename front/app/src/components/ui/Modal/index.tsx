import { ReactNode } from 'react';

import styles from './styles.module.css';

type ModalProps = {
  children: ReactNode
};

export const Modal: React.FC<ModalProps> = ({  children }) => {
  return (
    <div className={styles.modalOverlay}>
      <aside className={styles.modalBody}>
        {children}
      </aside>
    </div>
  );
};