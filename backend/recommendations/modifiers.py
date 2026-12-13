import math

def get_modifier_fields(ctx, fn):
    modifier_fields = ctx.get("modifier_fields", {})
    return modifier_fields.get(fn.__name__)

def hidden_gems(ctx):
    fields = get_modifier_fields(ctx, hidden_gems)
    anime = ctx.get("anime", {})
    mean, popularity = anime.get("mean_score"), anime.get("popularity")
    threshold = fields.get("q1_popularity")

    if popularity >= threshold: return 0.0

    # might let the user modify these.
    MAX_BONUS = 10.0
    IDEAL_SCORE = 85.0 
    WIDTH = 10.0

    return MAX_BONUS * math.exp(
        -((mean - IDEAL_SCORE) ** 2) / (2 * (WIDTH ** 2))
    ) if mean < IDEAL_SCORE else 1.0

def short_and_sweet(ctx):
    anime = ctx.get("anime", {})
    episodes = anime.get("episodes", 0)

    if episodes == 0: 
        return 0.0

    MAX_BONUS = 10.0
    MAX_PENALTY = 8.0
    IDEAL_EPISODES = 6.0
    HALF_LIFE = 12.0    
    PENALTY_HALF_LIFE = 25.0  
    NEUTRAL_THRESHOLD = 24.0 

    if episodes <= NEUTRAL_THRESHOLD:
        distance = abs(episodes - IDEAL_EPISODES)
        bonus_curve = math.exp(
            -math.log(2) * distance / HALF_LIFE
        )
        return MAX_BONUS * bonus_curve
        
    else:
        overshoot = episodes - NEUTRAL_THRESHOLD
        penalty_curve = 1 - math.exp(
            -math.log(2) * overshoot / PENALTY_HALF_LIFE
        )
        return -(MAX_PENALTY * penalty_curve)

def long_haul(ctx):
    anime = ctx.get("anime", {})
    episodes = anime.get("episodes", 0)

    if episodes == 0: 
        return 0.0

    MAX_BONUS = 10.0
    MAX_PENALTY = 8.0
    IDEAL_MINIMUM = 26.0  
    HALF_LIFE = 60.0    
    PENALTY_HALF_LIFE = 15.0 

    if episodes < IDEAL_MINIMUM:
        shortfall = IDEAL_MINIMUM - episodes
        penalty_curve = 1 - math.exp(
            -math.log(2) * shortfall / PENALTY_HALF_LIFE
        )
        return -(MAX_PENALTY * penalty_curve)
        
    else:
        bonus_curve = 1 - math.exp(
            -math.log(2) * (episodes - IDEAL_MINIMUM) / HALF_LIFE
        )
        return MAX_BONUS * bonus_curve

MODIFIERS = {
    "hidden_gems": hidden_gems,
    "short_and_sweet": short_and_sweet,
    "long_haul": long_haul
}
