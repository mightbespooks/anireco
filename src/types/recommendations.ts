export interface PointsBreakdown {
  genres: number;
  staff: number;
  studios: number;
  tags: number;
  [key: string]: number;
}

export interface AlgorithmScore {
  base_score: number;
  recommendation_points: number;
  total_score: number;
  points_breakdown: PointsBreakdown;
  [key: string]: number | PointsBreakdown;
}

export interface AnimeTag {
  name: string;
  similarity: number;
  isMediaSpoiler: boolean;
}

export interface AnimeRecommendation {
  anime_id: number;
  title: string;
  cover: string;
  mean_score: number;
  popularity: number;
  rank: number;
  genres: string[];
  tags: AnimeTag[];
  algorithm_score: AlgorithmScore;
}

export interface RecommendationsResponse {
  count: number;
  recommendations: AnimeRecommendation[];
}