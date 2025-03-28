import styles from './styles.module.css';

type StringButtonProps = { 
  children: string;
  onClick: () => void;
  disabled?: boolean;
};

export const StringButton: React.FC<StringButtonProps> = ({ children, onClick, disabled = false }) => {
    return (
      <button 
        onClick={onClick}
        disabled={disabled}
        className={styles.stringButton}
      >
        {children}
      </button>
    );
  };