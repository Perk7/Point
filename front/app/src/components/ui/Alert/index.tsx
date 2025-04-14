import styles from './styles.module.css';

type AlertProps = {
  success: boolean;
  message: string;
  onDark?: boolean;
};

export const Alert: React.FC<AlertProps> = ({ success, message, onDark=false }) => {
  return (
    <div
      className={`
          ${styles.alert} 
          ${success ? styles.success : styles.warning} 
          ${onDark ? styles.brightness : ''}`}
      >
      {message}
    </div>
  );
};