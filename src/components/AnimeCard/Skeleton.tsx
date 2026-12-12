import styles from './AnimeCard.module.css';

export default function Skeleton() {
    return (
        <div className={styles['anime-card']}>
            <div className={`${styles['skeleton-cover']}`} />

            <div className={styles['card-content']}>
                <div className={styles['card-header']}>
                    <div className={styles['rank-container']}>
                        <div className={`${styles.skeleton} ${styles['skeleton-badge']}`} />
                        <div className={`${styles.skeleton} ${styles['skeleton-points']}`} />
                    </div>
                    <div className={`${styles.skeleton} ${styles['skeleton-badge']}`} />
                </div>

                <div className={`${styles.skeleton} ${styles['skeleton-title']}`} />

                <div className={styles['attributes-container']}>
                    <div className={`${styles.skeleton} ${styles['skeleton-chip']}`} />
                    <div className={`${styles.skeleton} ${styles['skeleton-chip']}`} />
                    <div className={`${styles.skeleton} ${styles['skeleton-chip']}`} />
                    <div className={`${styles.skeleton} ${styles['skeleton-chip']}`} />
                </div>

                <div className={styles['card-footer']}>
                    <div className={styles['stats-row']}>
                        <div className={`${styles.skeleton} ${styles['skeleton-stat']}`} />
                        <div className={`${styles.skeleton} ${styles['skeleton-stat']}`} />
                        <div className={`${styles.skeleton} ${styles['skeleton-stat']}`} />
                    </div>
                </div>
            </div>
        </div>
    )
}