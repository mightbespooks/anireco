import requests
import queries as gql
import recommendations.helpers as helpers
import recommendations.calculations as calculations
from datetime import datetime
from fastapi import FastAPI, Body, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func
from sqlalchemy.orm import Session
from database import *

ANILIST_URL = "https://graphql.anilist.co"
ENTITY_KEYS = {
    "genres":  "genre",
    "tags":    "tag",
    "studios": "studio",
    "staff":   "staff",
}

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_or_create_entity(db, model, cache_map, lookup_key, create_attrs, id_field_name):
    if lookup_key not in cache_map:
        entity = model(**create_attrs)
        db.add(entity)
        db.flush()
        cache_map[lookup_key] = getattr(entity, id_field_name)
    return cache_map[lookup_key]

def get_affinities(db, model, user_id: int, id_attr: str):
    rows = db.query(model).filter_by(user_id = user_id).all()
    return { getattr(row, id_attr): row.multiplier for row in rows }

def prepare_modifiers(active_modifiers, candidates):
    modifier_data = {}

    # q1 popularity
    if "hidden_gems" in active_modifiers:
        popularities = [
            anime.popularity
            for anime in candidates
            if anime.popularity is not None
        ]
        q1_popularity = None
        if popularities:
            popularities.sort()
            q1_popularity = popularities[max(0, (len(popularities) - 1) // 4)]

        modifier_data["hidden_gems"] = {
            "q1_popularity": q1_popularity,
        }

    return modifier_data

@app.post("/api/import_user/{username}")
async def import_user(username: str, db: Session = Depends(get_db)):
    response = requests.post(ANILIST_URL, json={
        "query": gql.IMPORT_USER,
        "variables": {"username": username}
    })
    data = response.json().get("data")

    genre_map = {genre.name: genre.genre_id for genre in db.query(Genre).all()}
    tag_map = {tag.name: tag.tag_id for tag in db.query(Tag).all()}
    studio_map = {studio.name: studio.studio_id for studio in db.query(Studio).all()}
    staff_map = {staff.name: staff.staff_id for staff in db.query(Staff).all()}
    entity_maps = {
        "genres": genre_map,    
        "tags": tag_map,        
        "studios": studio_map,  
        "staff": staff_map     
    }

    lists = data.get("MediaListCollection").get("lists")
    existing_map = {
        anime.anilist_id: anime 
        for anime in db.query(Anime).all()
    }

    user = data.get("User")
    existing_user = db.query(User).filter(User.username == username).first()
    if existing_user:
        existing_user.last_updated = datetime.now() 
        existing_user.pfp = user.get("avatar").get("large")
        current_user_id = existing_user.user_id
    else:
        new_user = User(
            username = username,
            last_updated = datetime.now(),
            pfp = user.get("avatar").get("large")
        )
        db.add(new_user)
        db.flush()
        current_user_id = new_user.user_id

    raw_anime = []
    for l in lists:
        if l.get("isCustomList"):
            continue

        for entry in l.get("entries", []):
            media = entry.get("media", {})
            if media.get("status") == "NOT_YET_RELEASED":
                continue

            anilist_id = media.get("id")
            fields = {
                "anilist_id": anilist_id,
                "title": media.get("title"),
                "format": media.get("format"),
                "episodes": media.get("episodes"),
                "status": media.get("status"),
                "start_date": helpers.format_date(media.get("startDate")),
                "end_date": helpers.format_date(media.get("endDate")),
                "mean_score": media.get("meanScore"),
                "popularity": media.get("popularity"),
                "source": media.get("source"),
                "cover": media.get("coverImage", {}).get("large"),
            }

            if anilist_id in existing_map:
                existing_anime = existing_map[anilist_id]
                for key, value in fields.items():
                    setattr(existing_anime, key, value)
            else:
                new_anime = Anime(**fields)
                db.add(new_anime)
                db.flush()
                existing_map[anilist_id] = new_anime
                existing_anime = new_anime

            list_status = entry.get("status")
            user_score = entry.get("score") or 0

            db.merge(User_Anime(
                user_id = current_user_id,
                anime_id = existing_map[anilist_id].anime_id,
                list_status = list_status,
                score = user_score
            ))

            for genre in media.get("genres", []):
                genre_id = get_or_create_entity(
                    db = db,
                    model = Genre,
                    cache_map = genre_map,
                    lookup_key = genre,
                    create_attrs = {"name": genre},
                    id_field_name = "genre_id"
                )

                db.merge(AnimeGenre(
                    anime_id = existing_anime.anime_id,
                    genre_id = genre_id
                ))

            for tag in media.get("tags", []):
                tag_name = tag.get("name")
    
                tag_id = get_or_create_entity(
                    db = db,
                    model = Tag,
                    cache_map = tag_map,
                    lookup_key = tag_name,
                    create_attrs = {"name": tag_name},
                    id_field_name = "tag_id"
                )

                db.merge(AnimeTag(
                    anime_id = existing_anime.anime_id,
                    tag_id = tag_id,
                    similarity = tag.get("rank", 0),
                    isMediaSpoiler = tag.get("isMediaSpoiler", False)
                ))

            for studio_edge in media.get("studios", {}).get("edges", []):
                studio_node = studio_edge.get("node", {})
                studio_anilist_id = studio_node.get("id")
                studio_name = studio_node.get("name")

                if not studio_edge.get("isMain"):
                    continue 

                studio_id = get_or_create_entity(
                    db = db,
                    model = Studio,
                    cache_map = studio_map,
                    lookup_key = studio_name,
                    create_attrs = {"anilist_id": studio_anilist_id, "name": studio_name},
                    id_field_name = "studio_id"
                )

                db.merge(AnimeStudio(
                    anime_id = existing_anime.anime_id,
                    studio_id = studio_id
                ))

            for staff_edge in media.get("staff", {}).get("edges", []):
                role = staff_edge.get("role")
                if role.lower() not in calculations.STAFF_ROLES:
                    continue

                staff_node = staff_edge.get("node", {})
                staff_anilist_id = staff_node.get("id")
                staff_name = staff_node.get("name", {})
                full_name = " ".join(
                    p for p in [
                        staff_name.get("first"),
                        staff_name.get("last")
                    ]
                    if p
                )

                staff_id = get_or_create_entity(
                    db = db,
                    model = Staff,
                    cache_map = staff_map,
                    lookup_key = full_name,
                    create_attrs = {"anilist_id": staff_anilist_id, "name": full_name},
                    id_field_name = "staff_id"
                )

                db.merge(AnimeStaff(
                    anime_id = existing_anime.anime_id,
                    staff_id = staff_id,
                    role = role
                ))

            for rank, rec_node in enumerate(media.get("recommendations", {}).get("nodes", []), start = 1):
                media_rec = rec_node.get("mediaRecommendation")
                if not media_rec:
                    continue

                rec_anilist_id = media_rec.get("id")
                rec_anime = existing_map.get(rec_anilist_id)
                if not rec_anime:
                    rec_fields = {
                        "anilist_id": rec_anilist_id,
                        "title": media_rec.get("title"),
                        "format": media_rec.get("format"),
                        "episodes": media_rec.get("episodes"),
                        "status": media_rec.get("status"),
                        "start_date": helpers.format_date(media_rec.get("startDate")),
                        "end_date": helpers.format_date(media_rec.get("endDate")),
                        "mean_score": media_rec.get("meanScore"),
                        "popularity": media_rec.get("popularity"),
                        "source": media_rec.get("source"),
                        "cover": media_rec.get("coverImage", {}).get("large"),
                    }
                    rec_anime = Anime(**rec_fields)
                    db.add(rec_anime)
                    db.flush()
                    existing_map[rec_anilist_id] = rec_anime
                
                db.merge(AnilistRecommendations(
                    anime_id = existing_anime.anime_id,
                    recommended_anime_id = rec_anime.anime_id, 
                    rank = rank
                ))

            raw_anime.append({
                **media,  
                "list_status": list_status, 
                "score": user_score    
            })

    rated_scores = [e["score"] for e in raw_anime if e.get("score", 0) > 0]
    user_avg = sum(rated_scores) / len(rated_scores) if rated_scores else 5.5

    affinities = {}
    for category, entity_key in ENTITY_KEYS.items():
        affinities[category] = calculations.affinity_score(
            anime_list = raw_anime,
            category = category,
            user_avg = user_avg,
            entity_key = entity_key,
            entity_map = entity_maps[category],
        )

    for entry in affinities["genres"]:
        db.merge(UserGenreAffinity(
            user_id = current_user_id,
            genre_id = entry["genre_id"],
            mean = entry["affinity"]["mean"],
            count = entry["affinity"]["count"],
            multiplier = entry["affinity"]["multiplier"]
        ))

    for entry in affinities["tags"]:
        db.merge(UserTagAffinity(
            user_id = current_user_id,
            tag_id = entry["tag_id"],
            mean = entry["affinity"]["mean"],
            count = entry["affinity"]["count"],
            multiplier = entry["affinity"]["multiplier"]
        ))

    for entry in affinities["studios"]:
        studio_id = entry.get("studio_id")
        if studio_id:
            db.merge(UserStudioAffinity(
                user_id = current_user_id,
                studio_id = entry["studio_id"],
                mean = entry["affinity"]["mean"],
                count = entry["affinity"]["count"],
                multiplier = entry["affinity"]["multiplier"]
            ))

    for entry in affinities["staff"]:
        staff_id = entry.get("staff_id")
        if staff_id:
            db.merge(UserStaffAffinity(
                user_id = current_user_id,
                staff_id = entry["staff_id"],
                mean = entry["affinity"]["mean"],
                count = entry["affinity"]["count"],
                multiplier = entry["affinity"]["multiplier"]
            ))
    
    db.commit()

    return { "message": f"User {username} has been imported successfully!" }

@app.post("/api/recommendations/{username}")
async def recommendations(
    username: str, 
    user_presets: dict[str, Any] | None = Body(default=None), 
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code = 404, detail = f'User {username} not found. Please try importing your list data.')

    # raw affinities
    raw_genres = db.query(UserGenreAffinity).filter_by(user_id = user.user_id).all()
    raw_tags = db.query(UserTagAffinity).filter_by(user_id = user.user_id).all()
    raw_studios = db.query(UserStudioAffinity).filter_by(user_id = user.user_id).all()
    raw_staff = db.query(UserStaffAffinity).filter_by(user_id = user.user_id).all()

    # map ids back to names
    genre_names = {g.genre_id: g.name for g in db.query(Genre).all()}
    tag_names = {t.tag_id: t.name for t in db.query(Tag).all()}
    studio_names = {s.studio_id: s.name for s in db.query(Studio).all()}
    staff_names = {st.staff_id: st.name for st in db.query(Staff).all()}
    genre_affinities = {genre_names[a.genre_id]: a.multiplier for a in raw_genres if a.genre_id in genre_names}
    tag_affinities = {tag_names[a.tag_id]: a.multiplier for a in raw_tags if a.tag_id in tag_names}
    studio_affinities = {studio_names[a.studio_id]: a.multiplier for a in raw_studios if a.studio_id in studio_names}
    staff_affinities = {staff_names[a.staff_id]: a.multiplier for a in raw_staff if a.staff_id in staff_names}

    candidates = (
        db.query(Anime)
        .join(User_Anime, Anime.anime_id == User_Anime.anime_id)
        .filter(
            User_Anime.user_id == user.user_id,
            User_Anime.list_status.in_(["PLANNING", "PAUSED"])
        )
        .all()
    )

    # find the max popularity within a user's list
    user_list_anime_ids = db.query(User_Anime.anime_id).filter(User_Anime.user_id == user.user_id)
    max_popularity = db.query(func.max(Anime.popularity)).filter(Anime.anime_id.in_(user_list_anime_ids)).scalar() or 1

    # fetch any fields only relevant to selected user preset modifiers.
    active_modifiers = (user_presets or {}).get("modifiers") or []
    modifier_fields = prepare_modifiers(active_modifiers, candidates) if active_modifiers else {}
    include_episodes = bool({"short_and_sweet", "long_haul"} & set(active_modifiers))

    scored_candidates = []
    for anime in candidates:
        # extract category fields
        genres = [g_rel.genre.name for g_rel in db.query(AnimeGenre).join(Genre).filter(AnimeGenre.anime_id == anime.anime_id).all()]
        tags = [
            {"name": t_rel.tag.name, "similarity": t_rel.similarity, "isMediaSpoiler": t_rel.isMediaSpoiler} 
            for t_rel in db.query(AnimeTag).join(Tag).filter(AnimeTag.anime_id == anime.anime_id).all()
        ]
        studios = [s_rel.studio.name for s_rel in db.query(AnimeStudio).join(Studio).filter(AnimeStudio.anime_id == anime.anime_id).all()]
        all_staff_rels = db.query(AnimeStaff).join(Staff).filter(AnimeStaff.anime_id == anime.anime_id).all()
        staff = [
            st_rel.staff.name 
            for st_rel in all_staff_rels 
            if (st_rel.role or "").lower() in calculations.STAFF_ROLES
        ]

        # extract anilist recs
        recs_query = (
            db.query(AnilistRecommendations, User_Anime)
            .outerjoin(User_Anime, (User_Anime.anime_id == AnilistRecommendations.recommended_anime_id) & (User_Anime.user_id == user.user_id))
            .filter(AnilistRecommendations.anime_id == anime.anime_id)
            .all()
        )
        anilist_recommendations = []
        for rec, user_rec_status in recs_query:
            anilist_recommendations.append({
                "rank": rec.rank,
                "score": user_rec_status.score if user_rec_status else None,
                "status": user_rec_status.list_status if user_rec_status else None
            })

        anime_data = {
            "mean_score": anime.mean_score,
            "popularity": anime.popularity,
            "anime_id": anime.anime_id,
            **({"episodes": anime.episodes} if include_episodes else {}),
        }

        result = calculations.calculate_desirability(
            anime = anime_data,
            max_popularity = max_popularity,
            anilist_recommendations = anilist_recommendations,
            genres = genres,
            tags = tags,
            studios = studios,
            staff = staff, 
            genre_affinities = genre_affinities,
            tag_affinities = tag_affinities,
            studio_affinities = studio_affinities,
            staff_affinities = staff_affinities,
            modifier_fields = modifier_fields,
            user_presets = user_presets or {}
        )

        scored_candidates.append({
            "anime_id": anime.anilist_id,
            "title": anime.title,
            "cover": anime.cover,
            "mean_score": anime.mean_score,
            "popularity": anime.popularity,
            "algorithm_score": result,
            "genres": genres,
            "tags": tags,
            "studios": studios
        })

    scored_candidates.sort(key=lambda x: x["algorithm_score"]["total_score"], reverse=True)
    for i, a in enumerate(scored_candidates):
        a["rank"] = i + 1
    
    return {
        "count": len(scored_candidates),
        "recommendations": scored_candidates
    }


@app.get("/api/anime/{id}")
async def recommendations(id: str, db: Session = Depends(get_db)):
    anime = db.query(Anime).where(Anime.anime_id == id).first()
    return { "anime": anime }