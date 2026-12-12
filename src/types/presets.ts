export interface UserPresets {
  multipliers?: {
    base_score?: number;
    genres?: number;
    tags?: number;
    studios?: number;
    staff?: number;
    anilist_recommendations?: number;
  };
  modifiers?: string[];
}