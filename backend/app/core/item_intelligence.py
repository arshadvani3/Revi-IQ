"""Item intelligence: semantic embeddings per menu item and a global
co-occurrence matrix across all orders.

Embeddings let candidate generation broaden gracefully when a customer's
history is thin (cold start) — we can find items *semantically* similar to
what's in the cart even with zero co-occurrence data.

Co-occurrence is the core "what pairs well" signal: how often item A shows
up in the same order as item B, across the whole synthetic dataset.
"""

from collections import defaultdict
from functools import lru_cache
from itertools import combinations
from pathlib import Path
from typing import Optional

import numpy as np

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"


def build_co_occurrence(orders: list) -> dict:
    """Return {item_id: {other_item_id: count}} across all orders.

    Only counts pairs within the same order (same restaurant, same cart) —
    cross-restaurant pairs aren't meaningful since a diner can't add a boba
    item to a taco truck cart.
    """
    co_occurrence = defaultdict(lambda: defaultdict(int))

    for order in orders:
        item_ids = sorted(set(order["item_ids"]))
        for a, b in combinations(item_ids, 2):
            co_occurrence[a][b] += 1
            co_occurrence[b][a] += 1

    return {k: dict(v) for k, v in co_occurrence.items()}


def co_occurrence_score(co_occurrence: dict, item_id: str, candidate_id: str) -> int:
    return co_occurrence.get(item_id, {}).get(candidate_id, 0)


@lru_cache(maxsize=1)
def _get_embedding_model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(EMBEDDING_MODEL_NAME)


def build_item_embeddings(menus: dict) -> dict:
    """Return {item_id: np.ndarray} embedding menu item name + category.

    Loads the sentence-transformers model lazily (it's a few-hundred-MB
    download on first use) so importing this module doesn't force it.
    """
    model = _get_embedding_model()

    item_ids = []
    texts = []
    for restaurant_id, items in menus.items():
        for item in items:
            item_ids.append(item["id"])
            texts.append(f"{item['name']} ({item['category']})")

    vectors = model.encode(texts, normalize_embeddings=True)
    return {item_id: vec for item_id, vec in zip(item_ids, vectors)}


def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    # Embeddings are pre-normalized, so dot product == cosine similarity.
    return float(np.dot(vec_a, vec_b))


def most_similar_items(
    embeddings: dict,
    item_id: str,
    candidate_ids: list,
    top_k: Optional[int] = None,
) -> list:
    """Return candidate_ids ranked by embedding similarity to item_id,
    as a list of (candidate_id, similarity) tuples.
    """
    if item_id not in embeddings:
        return []

    anchor = embeddings[item_id]
    scored = [
        (cid, cosine_similarity(anchor, embeddings[cid]))
        for cid in candidate_ids
        if cid in embeddings and cid != item_id
    ]
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:top_k] if top_k else scored


if __name__ == "__main__":
    import json

    with open(DATA_DIR / "orders.json") as f:
        orders = json.load(f)
    with open(DATA_DIR / "menus.json") as f:
        menus = json.load(f)

    co_occ = build_co_occurrence(orders)
    print(f"Co-occurrence built for {len(co_occ)} items")

    embeddings = build_item_embeddings(menus)
    print(f"Embeddings built for {len(embeddings)} items, dim={next(iter(embeddings.values())).shape[0]}")
