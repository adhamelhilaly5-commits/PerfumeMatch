from flask import Flask, request, jsonify
from urllib.parse import quote_plus
import re
import os
import json
from pathlib import Path
from urllib.request import urlopen

import numpy as np
from functools import lru_cache

app = Flask(__name__)

from data_source import BASE_DIR, load_perfumes, perfume_gender, normalize_gender

# الداتا بتتقري من Firestore (أو من CSV كاحتياطي) - شوف data_source.py
perfumes = load_perfumes()


@app.get("/health")
@app.get("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "PerfumeMatch API",
        "ai_ready": engine_ready,
        "embeddings_ready": embeddings_ready,
        "embeddings_error": embeddings_error,
        "firebase_ready": app.config.get("FIREBASE_READY", False),
        "firebase_error": app.config.get("FIREBASE_ERROR")
    })


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def split_values(value):
    return {
        item.strip(" []'\"").lower()
        for item in re.split(r"[,;|]", value or "")
        if item.strip(" []'\"")
    }


def split_list(value):
    """Same as split_values but keeps order (used for the scent pyramid)."""
    return [
        item.strip(" []'\"").lower()
        for item in re.split(r"[,;|]", value or "")
        if item.strip(" []'\"")
    ]


def get_notes(perfume):
    return set().union(*(split_values(perfume.get(field, "")) for field in ("notes", "top_notes", "heart_notes", "base_notes")))


# ---------------------------------------------------------------------------
# Semantic recommendation engine
PYRAMID_WEIGHTS = {"top": 1, "heart": 2, "base": 3}
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
model = None
DIM = 384
engine_ready = False
embeddings_ready = False
precomputed_ids = None
embeddings_error = None


def load_precomputed_embeddings():
    global embeddings_ready, precomputed_ids, perfume_embeddings, id_to_index, all_notes, embeddings_error
    embeddings_file = BASE_DIR / "perfume_embeddings.npy"
    ids_file = BASE_DIR / "perfume_embedding_ids.json"
    if os.environ.get("VERCEL") and (
        not embeddings_file.exists() or not ids_file.exists()
    ):
        tmp_embeddings = Path("/tmp/perfume_embeddings.npy")
        tmp_ids = Path("/tmp/perfume_embedding_ids.json")
        try:
            base_url = "https://raw.githubusercontent.com/adhamelhilaly5-commits/PerfumeMatch/main/backend"
            with urlopen(base_url + "/perfume_embeddings.npy", timeout=30) as response:
                tmp_embeddings.write_bytes(response.read())
            with urlopen(base_url + "/perfume_embedding_ids.json", timeout=30) as response:
                tmp_ids.write_bytes(response.read())
            embeddings_file = tmp_embeddings
            ids_file = tmp_ids
        except Exception as error:
            embeddings_error = type(error).__name__
            return False
    if not embeddings_file.exists() or not ids_file.exists():
        embeddings_error = "missing-files"
        return False
    try:
        arr = np.load(embeddings_file, mmap_mode="r", allow_pickle=False)
        precomputed_ids = json.loads(ids_file.read_text(encoding="utf-8"))
        if arr.shape != (len(precomputed_ids), DIM):
            embeddings_error = f"shape-mismatch:{arr.shape}"
            return False
        current_ids = [p["id"] for p in perfumes]
        if current_ids != precomputed_ids:
            embeddings_error = "ids-mismatch"
            return False
        perfume_embeddings = arr
        id_to_index = {p["id"]: i for i, p in enumerate(perfumes)}
        all_notes = set().union(*(get_notes(p) for p in perfumes))
        embeddings_ready = True
        return True
    except Exception as error:
        embeddings_error = type(error).__name__
        print(f"[main] Precomputed embeddings unavailable ({type(error).__name__}).")
        return False


def ensure_engine():
    global model, DIM, engine_ready
    if engine_ready:
        return
    try:
        from onnx_engine import OnnxSentenceEncoder
        model = OnnxSentenceEncoder(BASE_DIR / "onnx_model")
        DIM = model.dimension
        engine_ready = True
        if not embeddings_ready:
            if not load_precomputed_embeddings():
                rebuild_engine()
        return
    except Exception:
        pass
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer(MODEL_NAME, device="cpu")
        DIM = model.get_sentence_embedding_dimension()
        engine_ready = True
        if not embeddings_ready:
            if not load_precomputed_embeddings():
                rebuild_engine()
    except Exception as error:
        print(f"[main] Sentence-BERT unavailable ({type(error).__name__}).")


def normalize(vector):
    norm = np.linalg.norm(vector)
    return vector / norm if norm else vector


def note_text(notes):
    return "Fragrance notes: " + ", ".join(sorted(set(notes)))


def rebuild_engine():
    global perfume_embeddings, id_to_index, all_notes
    groups = []
    for perfume in perfumes:
        layers = [(split_list(perfume.get(layer + "_notes", "")), weight)
                  for layer, weight in PYRAMID_WEIGHTS.items()]
        layers = [(notes, weight) for notes, weight in layers if notes]
        if not layers and get_notes(perfume):
            layers = [(get_notes(perfume), 1)]
        groups.append([(note_text(notes), weight) for notes, weight in layers])
    id_to_index = {p["id"]: i for i, p in enumerate(perfumes)}
    all_notes = set().union(*(get_notes(p) for p in perfumes))
    if model is None:
        perfume_embeddings = np.zeros((len(perfumes), DIM), dtype=np.float32)
        return
    texts = sorted({text for group in groups for text, _ in group})
    encoded = (
        model.encode(texts, batch_size=32, normalize_embeddings=True,
                     convert_to_numpy=True, show_progress_bar=True)
        if model is not None and texts else []
    )
    lookup = dict(zip(texts, encoded))
    vectors = [normalize(sum((lookup[text] * weight for text, weight in group),
                             np.zeros(DIM, dtype=np.float32))) for group in groups]
    perfume_embeddings = np.asarray(vectors, dtype=np.float32).reshape(-1, DIM)


def add_perfume_runtime(perfume):
    global embeddings_ready
    ensure_engine()
    if model is None:
        return
    texts = []
    layers = [
        (split_list(perfume.get(layer + "_notes", "")), weight)
        for layer, weight in PYRAMID_WEIGHTS.items()
    ]
    layers = [(notes, weight) for notes, weight in layers if notes]
    if not layers:
        layers = [(get_notes(perfume), 1)]
    for notes, _ in layers:
        texts.append(note_text(notes))
    encoded = model.encode(texts, batch_size=32, normalize_embeddings=True,
                           convert_to_numpy=True, show_progress_bar=False)
    vector = np.zeros(DIM, dtype=np.float32)
    for row, (_, weight) in enumerate(layers):
        vector += encoded[row] * weight
    norm = np.linalg.norm(vector)
    vector = vector / norm if norm else vector
    if embeddings_ready:
        global perfume_embeddings, id_to_index, all_notes
        perfume_embeddings = np.vstack([perfume_embeddings, vector.astype(np.float32)])
    else:
        perfume_embeddings = np.vstack([perfume_embeddings, vector.astype(np.float32)])
        embeddings_ready = True
    id_to_index = {p["id"]: i for i, p in enumerate(perfumes)}
    all_notes = set().union(*(get_notes(p) for p in perfumes))


def delete_perfume_runtime(perfume_id):
    global perfume_embeddings, id_to_index, all_notes
    index = id_to_index.get(perfume_id)
    if index is None:
        return
    perfume_embeddings = np.delete(perfume_embeddings, index, axis=0)
    id_to_index = {p["id"]: i for i, p in enumerate(perfumes)}
    all_notes = set().union(*(get_notes(p) for p in perfumes))


if not load_precomputed_embeddings():
    rebuild_engine()


@lru_cache(maxsize=256)
def encode_preferences(notes):
    if model is None:
        return np.zeros(DIM, dtype=np.float32)
    return model.encode([note_text(notes)], normalize_embeddings=True,
                        convert_to_numpy=True, show_progress_bar=False)[0]


def user_cosine_scores(liked_notes):
    if not liked_notes:
        return np.zeros(len(perfumes), dtype=np.float32)
    user_vector = encode_preferences(tuple(sorted(liked_notes)))
    return np.clip(perfume_embeddings @ user_vector, 0, 1)


def similar_to(index, exclude_notes=None, limit=5, gender=""):
    """Top perfumes most similar to perfumes[index] using cosine similarity."""
    scores = np.clip(perfume_embeddings @ perfume_embeddings[index], 0, 1)
    results = []

    for other_index in np.argsort(-scores):
        if other_index == index:
            continue

        score = float(scores[other_index])
        if score <= 0:
            break

        other = perfumes[other_index]

        if gender and perfume_gender(other) != gender:
            continue

        if exclude_notes and exclude_notes & get_notes(other):
            continue

        results.append((other, score))

        if len(results) >= limit:
            break

    return results


def recommendation_item(other, score, base_notes):
    return {
        "name": other["name"],
        "house": other["house"],
        "image_url": other.get("image_url", ""),
        "family": other.get("family", ""),
        "match_score": round(score * 100, 1),
        "common_notes": sorted(base_notes & get_notes(other)),
    }


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def home():
    return "Welcome to PerfumeMatch"


@app.route("/api/search", methods=["GET"])
def search():
    name = request.args.get("name", "").strip().lower()

    if not name:
        return jsonify({"message": "Enter a perfume name"}), 400

    matches = [p for p in perfumes if p["name"].strip().lower() == name]

    if not matches:
        matches = [p for p in perfumes if name in p["name"].lower()]

    if not matches:
        return jsonify({"message": "Perfume not found"}), 404

    selected = matches[0]
    base_notes = get_notes(selected)

    recommendations = [
        recommendation_item(other, score, base_notes)
        for other, score in similar_to(id_to_index[selected["id"]], limit=5)
    ]

    return jsonify({
        "message": "Search successful",
        "perfume": selected["name"],
        "house": selected["house"],
        "image_url": selected.get("image_url", ""),
        "recommendations": recommendations
    })


@app.route("/api/preferences", methods=["GET"])
def preferences():
    notes = set()

    for perfume in perfumes:
        notes.update(get_notes(perfume))

    return jsonify({
        "notes": sorted(notes),
        "genders": ["Men", "Women", "Unisex"],
        "seasons": ["Spring", "Summer", "Autumn", "Winter"],
        "times": ["Day", "Night"],
        "occasions": [
            "Daily", "Work", "Casual",
            "Date", "Party", "Formal", "Home"
        ],
        "styles": [
            "Fresh", "Woody", "Floral",
            "Oriental", "Sweet", "Citrus",
            "Spicy", "Amber"
        ]
    })


@app.route("/api/recommend", methods=["POST"])
def recommend():
    data = request.get_json(silent=True) or {}

    raw_gender = str(data.get("gender", "")).strip()
    gender = normalize_gender(raw_gender)
    if raw_gender and raw_gender.lower() not in ("any", "all") and not gender:
        return jsonify({"message": "Invalid fragrance gender"}), 400

    liked = split_values(data.get("liked_notes", ""))
    disliked = split_values(data.get("disliked_notes", ""))

    season = data.get("season", "").lower().strip()
    time = data.get("time", "").lower().strip()
    occasion = data.get("occasion", "").lower().strip()
    style = data.get("style", "").lower().strip()
    extra = data.get("extra", "").lower().strip()


    for note in all_notes:
        pattern = r"(?<!\w)" + re.escape(note) + r"(?!\w)"

        if re.search(pattern, extra):
            negative = (
                r"(?:avoid|without|no|dislike|hate|"
                r"don't like|do not like|مش بحب|بدون)"
                r"\s+" + re.escape(note)
            )

            if re.search(negative, extra):
                disliked.add(note)
            else:
                liked.add(note)

    liked -= disliked
    if liked:
        ensure_engine()

    if season == "fall":
        season = "autumn"

    occasion_rules = {
        "daily": ["fresh", "citrus", "aromatic"],
        "work": ["fresh", "clean", "woody"],
        "casual": ["fresh", "fruity", "citrus"],
        "date": ["sweet", "amber", "floral"],
        "party": ["spicy", "sweet", "oriental"],
        "formal": ["woody", "amber", "oriental"],
        "home": ["soft", "musky", "powdery"]
    }

    if not any([liked, disliked, season, time, occasion, style, gender]):
        return jsonify({"message": "Please enter supported preferences."}), 400

    # Semantic embedding / cosine similarity between the user's liked notes and each perfume.
    # Scores are scaled by the best match so the closest perfume gets the full
    # 40 points of the "favorite notes" component.
    cosine_scores = user_cosine_scores(liked) if liked else None
    eligible = [i for i, perfume in enumerate(perfumes)
                if (not gender or perfume_gender(perfume) == gender)
                and not (disliked & get_notes(perfume))]
    best_cosine = max((float(cosine_scores[i]) for i in eligible), default=0.0) if cosine_scores is not None else 0.0

    results = []

    for index in eligible:
        perfume = perfumes[index]

        notes = get_notes(perfume)

        if disliked & notes:
            continue

        seasons = split_values(perfume.get("seasons", ""))
        times = split_values(perfume.get("times_of_day", ""))

        if "fall" in seasons:
            seasons.add("autumn")

        profile = " ".join([
            perfume.get("family", ""),
            perfume.get("secondary_family", ""),
            perfume.get("character", ""),
            perfume.get("description", "")
        ]).lower()

        score = 0
        maximum = 0
        reasons = []

        if liked:
            maximum += 40

            if best_cosine > 0:
                score += 40 * float(cosine_scores[index]) / best_cosine

            matched_notes = liked & notes

            if matched_notes:
                reasons.append(
                    "Contains your favorite notes: "
                    + ", ".join(sorted(matched_notes))
                )

        if season:
            maximum += 20

            if season in seasons:
                score += 20
                reasons.append("Suitable for " + season)

        if time:
            maximum += 15

            if time in times:
                score += 15
                reasons.append("Suitable for " + time + " use")

        if style:
            maximum += 15

            if style in profile:
                score += 15
                reasons.append("Matches your preferred fragrance style")

        if occasion:
            maximum += 10

            keywords = occasion_rules.get(occasion, [])

            if any(word in profile for word in keywords):
                score += 10
                reasons.append("Potentially suitable for " + occasion)

        if disliked:
            reasons.append("No listed disliked notes found")

        match_score = round(score / maximum * 100, 1) if maximum else None

        if match_score == 0:
            continue

        results.append((match_score or 0, index, notes, reasons))

    results.sort(key=lambda r: r[0], reverse=True)

    recommendations = []

    # Alternatives are computed only for the top 5 results (fast: NFR-P1).
    for match_score, index, notes, reasons in results[:10]:
        perfume = perfumes[index]

        shopping_query = quote_plus(
            perfume["name"] + " " + perfume["house"] + " perfume buy Egypt"
        )

        alternatives = [
            {
                "name": other["name"],
                "house": other["house"],
                "image_url": other.get("image_url", ""),
                "similarity": round(sim * 100, 1)
            }
            for other, sim in similar_to(index, exclude_notes=disliked, limit=3, gender=gender)
        ]

        recommendations.append({
            "name": perfume["name"],
            "house": perfume["house"],
            "image_url": perfume.get("image_url", ""),
            "family": perfume.get("family", ""),
            "match_score": match_score if (liked or season or time or occasion or style) else None,
            "gender": perfume_gender(perfume),
            "notes": sorted(notes),
            "reasons": reasons,
            "alternatives": alternatives,
            "buy_url": "https://www.google.com/search?q=" + shopping_query
        })

    return jsonify({
        "message": "Recommendations generated",
        "recommendations": recommendations
    })


@app.route("/api/suggestions", methods=["GET"])
def suggestions():
    query = request.args.get("q", "").strip().lower()

    if len(query) < 2:
        return jsonify([])

    matches = []

    for perfume in perfumes:
        name = perfume["name"]
        house = perfume["house"]
        concentration = perfume.get("concentration", "")

        searchable = f"{name} {house} {concentration}".lower()

        if query in searchable:
            matches.append({
                "id": perfume["id"],
                "name": name,
                "house": house,
                "image_url": perfume.get("image_url", ""),
                "concentration": concentration
            })

    return jsonify(matches)


@app.route("/api/similar", methods=["GET"])
def similar():
    perfume_id = request.args.get("id", "")

    index = id_to_index.get(perfume_id)

    if index is None:
        return jsonify({"message": "Perfume not found"}), 404

    selected = perfumes[index]
    base_notes = get_notes(selected)

    recommendations = [
        recommendation_item(other, score, base_notes)
        for other, score in similar_to(index, limit=5)
    ]

    return jsonify({
        "message": "Search successful",
        "perfume": selected["name"],
        "house": selected["house"],
        "image_url": selected.get("image_url", ""),
        "recommendations": recommendations
    })


import sys
from features import init_features
init_features(app, sys.modules[__name__])


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "0") == "1",
    )