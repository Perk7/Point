import styles from './styles.module.css';

type SubmitButtonProps = { 
  children: string;
  onClick: () => void;
  disabled?: boolean;
  className?: string;
};

export const SubmitButton: React.FC<SubmitButtonProps> = ({ children, onClick, disabled = false, className = '' }) => {
    return (
      <button 
        type='submit'
        onClick={onClick}
        disabled={disabled}
        className={`${styles.submitButton} ${className}`}
      >
        {children}
      </button>
    );
  };