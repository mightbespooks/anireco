import type { AnimeRecommendation } from "@/types/recommendations";
import { openAniListPage } from "@/utils/openAniListPage";
import styles from "./AnimeCard.module.css"

interface AnimeCardProps {
  anime: AnimeRecommendation;
  recsLength: number;
}

function calculateScoreColour(score: number): string {
    if (score === undefined || score === null) return '#64748b';

    const MIN_SCORE = 50;
    const MAX_SCORE = 90;

    const clamped = Math.max(MIN_SCORE, Math.min(MAX_SCORE, score));
    const hue = (
        (clamped - MIN_SCORE) / (MAX_SCORE - MIN_SCORE)
    ) * 120;

    return `hsl(${hue}, 85%, 40%)`;
}

function AnimeCard({anime, recsLength}: AnimeCardProps) {
    const genres = anime.genres || [];
    const tags = (anime.tags || []).slice(0, 10);

    return (
        <div className={styles['anime-card']}>
            <div>
                <img 
                    className={styles['card-poster']}
                    src={anime.cover} 
                    alt={anime.title.romaji || anime.title.english}
                    title={`View ${anime.title} on AniList`} 
                    onClick={() => openAniListPage(anime.anime_id)}
                />
            </div>

            <div className={styles['card-content']}>
                <div className={styles['card-header']}>
                    <div className={styles['rank-container']}>
                        <span className={styles['rank-badge']}>#{anime.rank}</span>
                        <span className={styles['total-count']}>of {recsLength}</span>
                    </div>

                    <span className={styles['points-badge']}>{anime.algorithm_score.total_score} pts</span>
                </div>

                {anime.title.romaji && anime.title.english && anime.title.romaji !== anime.title.english ? (
                    <h3 className={`${styles['anime-title']} ${styles['flip-container']}`}>
                        <span className={styles.word}>{anime.title.romaji}</span>
                        <span className={`${styles.word} ${styles['title-b']}`}>{anime.title.english}</span>
                    </h3>
                ) : (
                    <h3 className={styles['anime-title']}>
                        {anime.title.romaji || anime.title.english}
                    </h3>
                )}

                <div className={styles['attributes-container']}>
                    {genres.map((g, i) => (
                        <span 
                            key={`${g}-${i}`} 
                            className={`${styles['chip']} ${styles['genre-chip']}`}
                        >{g}</span>
                    ))}

                    {tags.map((t, i) => (
                        <span
                            key={`${t.name}-${i}`}
                            className={`${styles['chip']} ${styles['tag-chip']} ${t.isMediaSpoiler ? styles['spoiler'] : ''}`}
                        >
                            <span>{t.name}</span>
                        </span>
                    ))}
                </div>

                <div className={styles['card-footer']}>
                    <div className={styles['stats-row']}>
                        <div className={styles['stat-item']}>
                            <span className={styles['stat-label']}>Score</span>
                            <span className={`${styles['stat-value']}`} style={{color: calculateScoreColour(anime.mean_score)}}>{anime.mean_score}%</span>
                        </div>
                        <div className={styles['stat-item']}>
                            <span className={styles['stat-label']}>Popularity</span>
                            <span className={styles['stat-value']}>{(anime.popularity).toLocaleString()}</span>
                        </div>
                        <div className={styles['stat-item']}>
                            <span className={styles['stat-label']}>
                                Studio{anime.studios.length > 1 ? "s" : ""}
                            </span>
                            <span className={styles['stat-value']}>{anime.studios.join(", ")}</span>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}

export default AnimeCard