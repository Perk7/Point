import styles from './styles.module.css';

type SubmitButtonProps = { 
  children: string;
  onClick: () => void;
  disabled?: boolean;
};

export const SubmitButton: React.FC<SubmitButtonProps> = ({ children, onClick, disabled = false }) => {
    return (
      <button 
        type='submit'
        onClick={onClick}
        disabled={disabled}
        className={styles.submitButton}
      >
        {children}
      </button>
    );
  };