import { useState, useEffect } from 'react';
import AnimeCard from '@/components/AnimeCard/AnimeCard';
import Skeleton from './AnimeCard/Skeleton';
import type { RecommendationsResponse } from "@/types/recommendations";
import type { UserPresets } from '@/types/presets';
import { apiPost } from '@/utils/apiCalls';

function Main() {
    const [recommendations, setRecommendations] = useState<RecommendationsResponse | null>(null);
    // const [userPresets, setUserPresets] = useState<UserPresets>();
    const [userPresets, setUserPresets] = useState<UserPresets>({
        "modifiers": [
            "hidden_gems"
        ]
    });

    useEffect(() => {
        apiPost<RecommendationsResponse>('/api/recommendations/mightbespooks', userPresets)
        .then((data) => setRecommendations(data))
        .catch((err) => console.error(err));
    }, []);

    return (
        <div>
            {recommendations ?
            <div>
                {recommendations["recommendations"].map((item, i) => {
                    return (
                        <AnimeCard 
                            key={`${item.title}-${i}`}
                            anime={item} 
                            recsLength={recommendations.recommendations.length}
                        />
                    )
                })}
            </div>
            : (
                Array.from({ length: 4 }).map((_, index) => (
                    <Skeleton key={index} />
                ))
            )}
        </div>
    )
}

export default Main