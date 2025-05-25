import styles from './styles.module.css';

type IconButtonProps = { 
  iconLink: string;
  onClick: () => void;
  disabled?: boolean;
  className?: string;
  dark?: boolean;
  submit?: boolean;
  id?: string;
};

export const IconButton: React.FC<IconButtonProps> = ({ id='', iconLink, onClick, disabled=false, className='', dark=false, submit=false }) => {
    return (
      <button 
        id={id}
        type={submit ? 'submit' : 'button'}
        disabled={disabled} 
        className={`${styles.button} ${dark ? styles.dark : ''} ${className}`} 
        onClick={onClick}
      >
        <img src={iconLink} alt='button' />
      </button>
    );
  };