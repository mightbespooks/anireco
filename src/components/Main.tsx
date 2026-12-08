import { useState, useEffect } from 'react';
import AnimeCard from '@/components/AnimeCard/AnimeCard';
import type { RecommendationsResponse } from "@/types/recommendations";
import { apiGet } from '@/utils/apiGet';

function Main() {
    const [recommendations, setRecommendations] = useState<RecommendationsResponse | null>(null);
    useEffect(() => {
        apiGet<RecommendationsResponse>(`/api/recommendations/mightbespooks`)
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
                <p>Loading!</p> 
            )}
        </div>
    )
}

export default Main