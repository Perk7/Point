import styles from './styles.module.css';

type ButtonProps = { 
  children: string;
  onClick: () => void;
  disabled?: boolean;
  className?: string
};

export const Button: React.FC<ButtonProps> = ({ children, onClick, disabled = false, className='' }) => {
    return (
      <button 
        onClick={onClick}
        disabled={disabled}
        className={`${styles.button} ${className}`}
      >
        {children}
      </button>
    );
  };