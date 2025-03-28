import styles from './styles.module.css'

export const MainTitle: React.FC<{ children: string }> = ({ children }) => {
    return <h1 className={styles.mainTitle}>{children}</h1>;
};