"""Lever 3: cross-restaurant discovery.

Revi's real moat is the network, not any single restaurant: a customer's
taste, learned from restaurants they already visit, should surface other
restaurants in the network they haven't tried but would likely love. This
module builds that taste-matching layer on top of the same item embeddings
already used for upsell cold-start broadening (item_intelligence.py); it
does not build a parallel embedding system.

Two taste vectors, same 384-dim embedding space:
- customer taste vector: frequency-weighted average of the embeddings of
  every item a customer has ordered.
- restaurant taste vector: average of a restaurant's menu item embeddings,
  weighted by how popular each item is overall.

DiscoveryScore = 0.7 * cosine_similarity(customer, restaurant)
               + 0.3 * collaborative_score
where collaborative_score is the fraction of a customer's K nearest
taste-neighbors (by cosine similarity) who have actually visited that
restaurant, i.e. "customers similar to you also loved this place." Both
components are documented and inspectable, the same discipline as the
EV formula in upsell.py.
"""

from collections import Counter
from dataclasses import dataclass
from typing import Optional

import numpy as np

from app.core.item_intelligence import cosine_similarity

WEIGHT_TASTE_SIMILARITY = 0.7
WEIGHT_COLLABORATIVE = 0.3
COLLABORATIVE_K = 10


@dataclass
class DiscoveryCandidate:
    restaurant_id: str
    similarity_score: float
    collaborative_score: float
    discovery_score: float
    source: str  # "taste_match" | "cold_start_popularity"


def build_customer_taste_vector(customer_orders: list[dict], embeddings: dict) -> Optional[np.ndarray]:
    """Frequency-weighted average of item embeddings across a customer's
    order history. Returns None for true cold start (no orders, or no
    ordered items have known embeddings).
    """
    item_counts = Counter(item_id for order in customer_orders for item_id in order["item_ids"])
    if not item_counts:
        return None

    vectors, weights = [], []
    for item_id, count in item_counts.items():
        if item_id in embeddings:
            vectors.append(embeddings[item_id])
            weights.append(count)

    if not vectors:
        return None

    weights_arr = np.array(weights, dtype=float)
    weights_arr = weights_arr / weights_arr.sum()
    return np.average(np.array(vectors), axis=0, weights=weights_arr)


def build_restaurant_taste_vector(
    restaurant_id: str,
    menus: dict,
    embeddings: dict,
    item_popularity: Optional[dict] = None,
) -> Optional[np.ndarray]:
    """Popularity-weighted average of a restaurant's menu item embeddings,
    so best-sellers pull the vector more than rarely-ordered niche items.
    """
    items = menus.get(restaurant_id, [])
    vectors, weights = [], []
    for item in items:
        if item["id"] in embeddings:
            vectors.append(embeddings[item["id"]])
            popularity = item_popularity.get(item["id"], 1) if item_popularity else 1
            weights.append(max(popularity, 1))

    if not vectors:
        return None

    weights_arr = np.array(weights, dtype=float)
    weights_arr = weights_arr / weights_arr.sum()
    return np.average(np.array(vectors), axis=0, weights=weights_arr)


def build_all_restaurant_taste_vectors(menus: dict, embeddings: dict, item_popularity: dict) -> dict:
    return {
        restaurant_id: build_restaurant_taste_vector(restaurant_id, menus, embeddings, item_popularity)
        for restaurant_id in menus
    }


def build_all_customer_taste_vectors(orders: list[dict], profiles: dict, embeddings: dict) -> dict:
    """Precompute one taste vector per customer at startup, keyed by
    customer_id. Customers with no usable order history get None (handled
    as cold start by callers).
    """
    orders_by_customer: dict[str, list] = {}
    for order in orders:
        orders_by_customer.setdefault(order["customer_id"], []).append(order)

    return {
        customer_id: build_customer_taste_vector(orders_by_customer.get(customer_id, []), embeddings)
        for customer_id in profiles
    }


def get_visited_restaurants(customer_id: str, orders: list[dict]) -> set[str]:
    return {o["restaurant_id"] for o in orders if o["customer_id"] == customer_id}


def get_collaborative_score(
    customer_id: str,
    candidate_restaurant_id: str,
    customer_taste_vectors: dict,
    customer_visited_restaurants: dict,
    k: int = COLLABORATIVE_K,
) -> float:
    """Fraction of the k nearest taste-neighbors (excluding self) who have
    actually visited candidate_restaurant_id. A real, computable
    collaborative-filtering proxy: "customers similar to you also loved X."
    Brute-force cosine over ~400 vectors is instant, no ANN index needed at
    this scale.
    """
    my_vector = customer_taste_vectors.get(customer_id)
    if my_vector is None:
        return 0.0

    similarities = []
    for other_id, other_vector in customer_taste_vectors.items():
        if other_id == customer_id or other_vector is None:
            continue
        similarities.append((other_id, cosine_similarity(my_vector, other_vector)))

    if not similarities:
        return 0.0

    similarities.sort(key=lambda x: x[1], reverse=True)
    neighbors = similarities[:k]
    if not neighbors:
        return 0.0

    visits = sum(
        1 for other_id, _ in neighbors
        if candidate_restaurant_id in customer_visited_restaurants.get(other_id, set())
    )
    return visits / len(neighbors)


def _cold_start_ranking(
    candidate_restaurant_ids: list[str],
    restaurants_by_id: dict,
    item_popularity: dict,
    menus: dict,
    home_cluster: Optional[str] = None,
    restaurant_clusters: Optional[dict] = None,
) -> list[DiscoveryCandidate]:
    """No usable taste vector (true cold start / brand-new diner). Rank
    unvisited restaurants by overall item popularity within that
    restaurant, lightly biased toward the customer's home cluster if known.
    Never crashes, never returns empty for a non-empty candidate list.
    """
    def restaurant_popularity(restaurant_id: str) -> float:
        items = menus.get(restaurant_id, [])
        return sum(item_popularity.get(item["id"], 0) for item in items)

    scored = []
    for restaurant_id in candidate_restaurant_ids:
        score = restaurant_popularity(restaurant_id)
        if home_cluster and restaurant_clusters:
            if restaurant_id in restaurant_clusters.get(home_cluster, []):
                score *= 1.5  # light bias toward the one known preference signal
        scored.append((restaurant_id, score))

    scored.sort(key=lambda x: x[1], reverse=True)
    max_score = max((s for _, s in scored), default=1) or 1

    return [
        DiscoveryCandidate(
            restaurant_id=restaurant_id,
            similarity_score=0.0,
            collaborative_score=0.0,
            discovery_score=round(score / max_score, 4),
            source="cold_start_popularity",
        )
        for restaurant_id, score in scored
    ]


def rank_discovery_candidates(
    customer_id: str,
    visited_restaurants: set[str],
    all_restaurant_ids: list[str],
    customer_taste_vectors: dict,
    restaurant_taste_vectors: dict,
    customer_visited_restaurants: dict,
    item_popularity: dict,
    menus: dict,
    home_cluster: Optional[str] = None,
    restaurant_clusters: Optional[dict] = None,
) -> list[DiscoveryCandidate]:
    """Rank network restaurants the customer hasn't visited. Falls back to
    cold-start popularity ranking if the customer has no usable taste
    vector. Never crashes on an empty taste vector, never returns empty
    for a non-empty candidate set.
    """
    candidate_ids = [r for r in all_restaurant_ids if r not in visited_restaurants]
    if not candidate_ids:
        return []

    my_vector = customer_taste_vectors.get(customer_id)
    if my_vector is None:
        return _cold_start_ranking(candidate_ids, {}, item_popularity, menus, home_cluster, restaurant_clusters)

    candidates = []
    for restaurant_id in candidate_ids:
        restaurant_vector = restaurant_taste_vectors.get(restaurant_id)
        if restaurant_vector is None:
            continue

        similarity = max(0.0, min(1.0, cosine_similarity(my_vector, restaurant_vector)))
        collaborative = get_collaborative_score(
            customer_id, restaurant_id, customer_taste_vectors, customer_visited_restaurants
        )
        discovery_score = WEIGHT_TASTE_SIMILARITY * similarity + WEIGHT_COLLABORATIVE * collaborative

        candidates.append(
            DiscoveryCandidate(
                restaurant_id=restaurant_id,
                similarity_score=round(similarity, 4),
                collaborative_score=round(collaborative, 4),
                discovery_score=round(discovery_score, 4),
                source="taste_match",
            )
        )

    candidates.sort(key=lambda c: c.discovery_score, reverse=True)
    return candidates
