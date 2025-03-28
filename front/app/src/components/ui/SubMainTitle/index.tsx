import styles from './styles.module.css'

export const SubMainTitle: React.FC<{ children: string }> = ({ children }) => {
    return <h2 className={styles.subMainTitle}>{children}</h2>;
};