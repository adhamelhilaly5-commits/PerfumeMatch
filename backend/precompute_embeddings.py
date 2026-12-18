import hashlib
import json
import re

import numpy as np
from sentence_transformers import SentenceTransformer

import main


PYRAMID_WEIGHTS = {"top": 1, "heart": 2, "base": 3}


def split_values(value):
    return {
        item.strip(" []'\"").lower()
        for item in re.split(r"[,;|]", value or "")
        if item.strip(" []'\"")
    }


def split_list(value):
    return [
        item.strip(" []'\"").lower()
        for item in re.split(r"[,;|]", value or "")
        if item.strip(" []'\"")
    ]


def get_notes(perfume):
    return set().union(
        *(split_values(perfume.get(field, ""))
          for field in ("notes", "top_notes", "heart_notes", "base_notes"))
    )


def note_text(notes):
    return "Fragrance notes: " + ", ".join(sorted(set(notes)))


groups = []
for perfume in main.perfumes:
    layers = [
        (split_list(perfume.get(layer + "_notes", "")), weight)
        for layer, weight in PYRAMID_WEIGHTS.items()
    ]
    layers = [(notes, weight) for notes, weight in layers if notes]
    if not layers and get_notes(perfume):
        layers = [(get_notes(perfume), 1)]
    groups.append([
        (note_text(notes), weight)
        for notes, weight in layers
    ])

model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2",
    device="cpu",
)
texts = sorted({text for group in groups for text, _ in group})
encoded = model.encode(
    texts,
    batch_size=32,
    normalize_embeddings=True,
    convert_to_numpy=True,
    show_progress_bar=True,
)
lookup = dict(zip(texts, encoded))
dimension = model.get_sentence_embedding_dimension()

vectors = []
for group in groups:
    vector = np.zeros(dimension, dtype=np.float32)
    for text, weight in group:
        vector = vector + lookup[text] * weight
    norm = np.linalg.norm(vector)
    vectors.append(vector / norm if norm else vector)

arr = np.asarray(vectors, dtype=np.float32)
ids = [perfume["id"] for perfume in main.perfumes]
np.save("perfume_embeddings.npy", arr)
with open("perfume_embedding_ids.json", "w", encoding="utf-8") as handle:
    json.dump(ids, handle, ensure_ascii=False)
with open("perfume_embeddings.meta.json", "w", encoding="utf-8") as handle:
    json.dump(
        {
            "ids_hash": hashlib.sha256("\n".join(ids).encode("utf-8")).hexdigest(),
            "count": len(ids),
            "dimension": dimension,
        },
        handle,
    )

print(f"precomputed {arr.shape[0]} embeddings with dimension {dimension}")
