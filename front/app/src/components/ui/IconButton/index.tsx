import styles from './styles.module.css';

type IconButtonProps = { 
  iconLink: string;
  onClick: () => void;
  disabled?: boolean;
  className?: string;
  dark?: boolean;
  submit?: boolean
};

export const IconButton: React.FC<IconButtonProps> = ({ iconLink, onClick, disabled=false, className='', dark=false, submit=false }) => {
    return (
      <button 
        type={submit ? 'submit' : 'button'}
        disabled={disabled} 
        className={`${styles.button} ${dark ? styles.dark : ''} ${className}`} 
        onClick={onClick}
      >
        <img src={iconLink} alt='button' />
      </button>
    );
  };