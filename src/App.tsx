import { useState, useEffect } from 'react';
import Header from '@/components/Header/Header';
import AnimeCard from '@/components/AnimeCard/AnimeCard';
import type { RecommendationsResponse } from "@/types/recommendations";
import { apiGet } from '@/utils/apiGet';
import './App.css'

function App() {
  const [recommendations, setRecommendations] = useState<RecommendationsResponse | null>(null);
  useEffect(() => {
    apiGet<RecommendationsResponse>(`/api/recommendations/mightbespooks`)
      .then((data) => setRecommendations(data))
      .catch((err) => console.error(err));
  }, []);

  return (
    <div>
      <Header />
      {recommendations ?
        <div>
          {recommendations["recommendations"].map((item, i) => {
            return (
              <AnimeCard anime={item} recsLength={recommendations.recommendations.length}/>
            )
          })}
        </div>
      : (
       <p>Loading!</p> 
      )}
    </div>
  )
}

export default App