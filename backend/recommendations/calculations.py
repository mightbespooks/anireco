import math
from recommendations.modifiers import MODIFIERS

# come back to this idea later, maybe assign weights?
""" STAFF_ROLES = {
    "director", "chief director", "assistant director", "art director", 
    "series composition", "script", "original story", "original character design", "music"
} """

STAFF_ROLES = {
    "director", "chief director", "assistant director"
}

def category_mean(anime_list, category):
    """
    Calculates the average rating and watch count for every entity within a specific category.

    args:
        anime_list (dict): list of raw anime dictionaries from the user's list.
        category (str): category to extract (genres, tags, studios, staff).

    returns:
        dict: where keys are entity names and values are dicts containing the average and watch count.
    """
    scores = {}

    for anime in anime_list:
        score = anime.get("score", 0)
        
        if score != 0:
            data = anime.get(category, [])
            items = []

            # dict for studios or staff.
            if isinstance(data, dict) and "edges" in data:
                for edge in data.get("edges", []):
                    full_name = None

                    if category == "staff":
                        if edge.get("role").lower() in STAFF_ROLES:

                            staff_name = edge.get("node", {}).get("name", {})
                            full_name = " ".join(
                                p for p in [
                                    staff_name.get("first"),
                                    staff_name.get("last")
                                ]
                                if p
                            )
                            
                    elif category == "studios":
                        if not edge.get("isMain"):
                            continue

                        full_name = edge.get("node", {}).get("name")

                    if full_name:
                        items.append(full_name)

            # list for genres or tags.
            elif isinstance(data, list):
                for i in data:
                    if isinstance(i, dict):
                        items.append(i.get("name"))
                    else:
                        items.append(i)

            for name in items:
                if name not in scores:
                    scores[name] = []

                scores[name].append(score)

    return {
        name: {
            "mean": round(sum(vals) / len(vals), 2),
            "count": len(vals)
        }
        for name, vals in scores.items()
    }


def user_within_variance(anime_list):
    """
    Calculates the pooled variance of all the user's rating. Used to determine how much a user's
    ratings naturally fluctuate, influencing the strictness of the shrinkage algorithm.

    args:
        anime_list (dict): list of raw anime dictionaries from the user's list.
    
    returns:
        float: variance of the user's scores, or 6.25 as a fallback if fewer than 2 scores exist.
    """
    scores = [e["score"] for e in anime_list if e.get("score", 0) > 0]
    if len(scores) < 2:
        return 6.25
    
    m = sum(scores) / len(scores)
    return max(1e-6, sum((s - m) ** 2 for s in scores) / (len(scores) - 1))


def estimate_shrinkage_k(category_dict, within_var=None, default_k=5.0):
    """
    Computes the empirical Bayes shrinkage constant for a given category. k is the ratio of within-item
    variance to between-item variance, where a lower k means that a user's ratings are highly varied, and
    a lower k means the user rates everything similarly.

    args:
        category_dict (dict): mean and count, returned from category_mean()
        within_var (float, opt.): user's rating variance.
        default_k (float, opt.): fallback k if there isn't enough data.

    returns:
        float: shrinkage constant k, clamped between 1.0 and 50.0.
    """
    items = [(s["mean"], s["count"]) for s in category_dict.values()
             if s.get("count", 0) > 0]
    if len(items) < 3:
        return default_k

    n = sum(c for _, c in items)
    grand_mean = sum(m * c for m, c in items) / n
    between_var = sum(c * (m - grand_mean) ** 2 for m, c in items) / n

    if between_var <= 1e-6:
        return default_k

    wv = within_var if within_var is not None else 6.25
    return max(1.0, min(50.0, wv / between_var))


def affinity_score(anime_list, category, user_avg, entity_key, low=0.5, high=1.5, scale=2.0, k=None, entity_map=None):
    """
    Calculates affinity multipliers for every entity within a category. Blends the mean score with the user's
    overall average using Bayesian shrinkage to account for small sample sizes. 

    args:
        anime_list (dict): list of raw anime dictionaries from the user's list.
        category (str): category to evaluate (genres, tags, studios, staff).
        user_avg (float): user's overall mean score, 1-10.
        entity_key (str): singular name for the entity.
        low (float, opt.): minimum multiplier floor.
        high (float, opt.): maximum multiplier floor.
        scale (float, opt.): sensitivity, where a lower value reaches floors faster.  
        k (float, opt.): shrinkage constant, returned from estimate_shrinkage_k()
        entity_map (dict, opt.): dictionary to lookup database IDs by entity name.
    
    returns:
        list[dict]: list of dicts containing entity name, database ID and the affinity statistics.
    """
    category_dict = category_mean(anime_list, category)
    if not category_dict:
        return []

    if k is None:
        k = estimate_shrinkage_k(
            category_dict,
            within_var = user_within_variance(anime_list),
        )

    affinities = []
    for name, stats in category_dict.items():
        m, c = stats.get("mean"), stats.get("count", 0)
        if m is None or c == 0:
            continue

        trust = c / (c + k)
        expected = trust * m + (1 - trust) * user_avg

        deviation = expected - user_avg
        if deviation >= 0:
            reach = high - 1.0
        else:
            reach = 1.0 - low
        multiplier = round(1.0 + reach * math.tanh(deviation / scale), 3)

        result = {
            entity_key: name,
                "affinity": {
                "multiplier": multiplier,
                "score": round(expected, 3),
                "mean": round(m, 3),
                "count": c,
                "trust": round(trust, 3),
                "deviation": round(deviation, 3),
            }
        }

        if entity_map and name in entity_map:
            result[entity_key + "_id"] = entity_map[name]

        affinities.append(result)

    return affinities


def recommendation_bonus(recommendations):
    """
    Awards bonus points based on the user's relationship with the AniList recommendations listed on its entry page.

    args:
        recommendations (list[dict]): list of dictionaries containing the user score and status of the anime, and recommendation rank.
    
    returns:
        float: total bonus points, between -15.0 and 15.0.
    """
    if not recommendations: 
        return 0.0

    points = 0.0
    rank_weights = { 1: 1.0, 2: 0.8, 3: 0.6, 4: 0.4, 5: 0.2 }
    status_weights = { 
        "COMPLETED": 1.0, 
        "REPEATING": 0.8, 
        "CURRENT": 0.5, 
        "PAUSED": 0.2, 
        "PLANNING": 0.0, 
        "DROPPED": -1.0 
    }

    for rec in recommendations:
        score, rank, status = rec["score"], rec["rank"], rec["status"]

        rank_weight = rank_weights.get(rank, 0)
        if rank_weight == 0:
            continue

        if score is not None and score > 0:
            points += ((score - 5.5) * 0.8) * rank_weight
        # if not scored, fall back on list status.
        else:
            points += (status_weights.get(status, 0.0)) * 3.0 * rank_weight

    return max(-15.0, min(15.0, points))


def calculate_category_affinity(items, affinities, use_similarity=False):
    """
    Calculates a combined affinity multiplier for a sepcific category based on an anime's items and user affinities.

    args:
        items (list): items associated with the anime.
        affinities (dict): maps item names to user's affinity multiplier.
        use_similarity (bool, opt.): used for tags to apply a small bonus based on AniList similarity score.

    returns:
        float: combined affinity multiplier.
    """
    if not items: 
        return 1.0

    weighted_affinities = []
    for item in items:
        if isinstance(item, str): 
            name, similarity = item, 100
        else:
            name, similarity = item["name"], item.get("similarity") or 0

        affinity = affinities.get(name, 1.0)

        if use_similarity:
            similarity_bonus = (similarity / 100) * 0.05
            weighted_affinity = affinity + similarity_bonus
        else:
            weighted_affinity = affinity

        weighted_affinities.append(weighted_affinity)
    if not weighted_affinities:
        return 1.0

    weighted_affinities.sort(reverse = True)
    best_match = weighted_affinities[0]
    remaining = weighted_affinities[1:]
    bonus = sum(remaining) / len(remaining) * 0.1 if remaining else 0
    
    return best_match + bonus


def calculate_desirability(
    anime,
    max_popularity,
    anilist_recommendations,
    genres,
    tags,
    studios,
    staff,
    genre_affinities,
    tag_affinities,
    studio_affinities,
    staff_affinities,
    modifier_fields,
    user_presets
):
    """
    Calculates the final desirability score for an anime within a user's list.

    args:
        anime (dict): contains the mean score and popularity, used to calculate base score.
        max_popularity (int): highest popularity score in a user's list, used to normalize popularity logarithm.
        anilist_recommendations (list[dict]): recommendations related to this anime.
        genres (list[str]): genres associated with this anime.
        tags (list[str]): tags and their similarity in association with this anime.
        studios (list[str]): main studios associated.
        staff (list[str]): relevant staff members.
        genre_affinities (dict): user's genre multipliers.
        tag_affinities (dict): user's tag multipliers.
        studio_affinities (dict): user's studio multipliers.
        staff_affinities (dict): user's staff multipliers.
        modifier_fields ():
        user_presets (): 

    returns:
        dict: contains final score and points breakdown.
    """
    MAX_POINTS = {
        "genres": 30.0,   
        "tags": 20.0,    
        "studios": 15.0,   
        "staff": 15.0,  
        "anilist_recommendations": 15.0,         
    }
    
    multipliers = user_presets.get("multipliers") or {}
    genre_weight = MAX_POINTS["genres"] * multipliers.get("genres", 1.0)
    tag_weight = MAX_POINTS["tags"] * multipliers.get("tags", 1.0)
    studio_weight = MAX_POINTS["studios"] * multipliers.get("studios", 1.0)
    staff_weight = MAX_POINTS["staff"] * multipliers.get("staff", 1.0)
    recommendation_weight = MAX_POINTS["anilist_recommendations"] * multipliers.get("anilist_recommendations", 1.0)
    base_score_weight = multipliers.get("base_score", 1.0)

    mean_score = anime.get("mean_score") or 0
    popularity = anime.get("popularity") or 1
    base_score = (
        (0.8 * mean_score 
        + 0.2 * (100 * math.sqrt(
            math.log(popularity + 1) / math.log(max_popularity + 1)
        ))) * base_score_weight
    )

    genre_multiplier = calculate_category_affinity(genres, genre_affinities)
    tag_multiplier = calculate_category_affinity(tags, tag_affinities, True)
    studio_multiplier = calculate_category_affinity(studios, studio_affinities)
    staff_multiplier = calculate_category_affinity(staff, staff_affinities)

    genre_points = (genre_multiplier - 1.0) * genre_weight
    tag_points = (tag_multiplier - 1.0) * tag_weight
    studio_points = (studio_multiplier - 1.0) * studio_weight
    staff_points = (staff_multiplier - 1.0) * staff_weight
    total_affinity_points = genre_points + tag_points + studio_points + staff_points

    # AniList user-voted recommendation points
    raw_rec_points = recommendation_bonus(anilist_recommendations)
    recommendation_points = (raw_rec_points / 10.0) * recommendation_weight

    context = {
        "anime": anime,
        "max_popularity": max_popularity,
        "anilist_recommendations": anilist_recommendations,
        "genres": genres,
        "tags": tags,
        "studios": studios,
        "staff": staff,
        "genre_affinities": genre_affinities,
        "tag_affinities": tag_affinities,
        "studio_affinities": studio_affinities,
        "staff_affinities": staff_affinities,
        "user_presets": user_presets,
        "base_score": base_score,
        "total_affinity_points": total_affinity_points,
        "recommendation_points": recommendation_points,
        "modifier_fields": modifier_fields
    }

    modifier_points = 0.0
    for m in (user_presets or {}).get("modifiers") or []:
        modifier_fn = MODIFIERS.get(m)
        modifier_points += modifier_fn(context)

    total_score = base_score + total_affinity_points + recommendation_points + modifier_points

    return {
        "base_score": round(base_score, 2),
        "total_score": round(total_score, 2),
        "recommendation_points": round(recommendation_points, 2),
        "points_breakdown": {
            "genres": round(genre_points, 2),
            "tags": round(tag_points, 2),
            "studios": round(studio_points, 2),
            "staff": round(staff_points, 2)
        }
    }