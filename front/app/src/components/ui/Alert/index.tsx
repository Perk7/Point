import styles from './styles.module.css';

type AlertProps = {
  success: boolean;
  message: string;
};

export const Alert: React.FC<AlertProps> = ({ success, message }) => {
  return (
    <div className={`${styles.alert} ${success ? styles.success : styles.warning}`}>
      {message}
    </div>
  );
};