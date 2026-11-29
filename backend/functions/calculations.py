import math

STAFF_ROLES = {
    "director", "chief director", "assistant director", "art director", 
    "series composition", "script", "original story", "original character design", "music"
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