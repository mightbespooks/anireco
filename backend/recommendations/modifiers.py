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

    if mean < IDEAL_SCORE:
        curve = math.exp(-((mean - IDEAL_SCORE) ** 2) / (2 * (WIDTH ** 2)))
    else:
        curve = 1.0

    return MAX_BONUS * curve

MODIFIERS = {
    "hidden_gems": hidden_gems,
}
