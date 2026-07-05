"""Lever 1: Kiosk upsell candidate generation and expected-value ranking.

Two stages:
1. Candidate generation — items that pair well with what's already in the
   cart, biased toward the customer's known favorites/category, broadened
   with embeddings when history is thin (cold start).
2. EV ranking — rank candidates by EV = P(accept) * price, where P(accept)
   is an explainable blend of co-occurrence strength, personal affinity,
   and category fit. No black box: every factor is a documented, inspectable
   number in [0, 1].

This module has no LLM calls in it. It hands the top candidate + the full
ranked list (for the explain panel) to the phrasing layer.
"""

from dataclasses import dataclass, field
from typing import Optional

from app.core.item_intelligence import co_occurrence_score, most_similar_items
from app.core.reliability.dietary_filter import filter_items_by_dietary_restriction

# Weights for the P(accept) blend. Documented here so the formula is
# inspectable, not tuned magic numbers buried in code.
WEIGHT_CO_OCCURRENCE = 0.5
WEIGHT_PERSONAL_AFFINITY = 0.3
WEIGHT_CATEGORY_FIT = 0.2

# Co-occurrence counts are unbounded; this caps the normalization so a
# single wildly popular pair doesn't dominate every ranking.
CO_OCCURRENCE_NORMALIZATION_CAP = 40

MAX_CANDIDATES = 8


@dataclass
class UpsellCandidate:
    item_id: str
    price: float
    p_accept: float
    ev: float
    co_occurrence_component: float
    personal_affinity_component: float
    category_fit_component: float
    source: str  # "co_occurrence" | "embedding_fallback" | "popularity_fallback"


def _popularity_fallback(menu_items: list, cart_item_ids: set, top_k: int) -> list:
    """Used only when there's nothing else to rank on (true cold start,
    empty co-occurrence signal). Falls back to overall item popularity
    within the restaurant, excluding cart items.
    """
    candidates = [item for item in menu_items if item["id"] not in cart_item_ids]
    return candidates[:top_k]


def generate_candidates(
    cart_item_ids: list,
    restaurant_id: str,
    menu_items: list,
    co_occurrence: dict,
    embeddings: dict,
    item_popularity: dict,
    dietary_restriction: Optional[str] = None,
) -> list:
    """Return a list of candidate item dicts (from menu_items) not already
    in the cart, sourced from co-occurrence with cart items, broadened by
    embedding similarity if co-occurrence signal is thin.

    If dietary_restriction is set, items carrying that tag are filtered out
    of menu_items up front, as a hard pre-ranking guard: a customer with a
    known restriction must never see a violating item as a candidate, no
    matter how strong its co-occurrence score would otherwise be.
    """
    menu_items = filter_items_by_dietary_restriction(menu_items, dietary_restriction)
    cart_set = set(cart_item_ids)
    menu_by_id = {item["id"]: item for item in menu_items}

    scored = {}
    for cart_item in cart_item_ids:
        for candidate_id, count in co_occurrence.get(cart_item, {}).items():
            if candidate_id in cart_set or candidate_id not in menu_by_id:
                continue
            scored[candidate_id] = scored.get(candidate_id, 0) + count

    candidates = []
    for candidate_id, score in scored.items():
        candidates.append((menu_by_id[candidate_id], "co_occurrence"))

    # Cold start / thin history: broaden with embedding similarity to
    # whatever's in the cart so we're not left with zero candidates.
    if len(candidates) < 3 and cart_item_ids:
        remaining_ids = [
            item["id"] for item in menu_items
            if item["id"] not in cart_set and item["id"] not in scored
        ]
        for cart_item in cart_item_ids:
            similar = most_similar_items(embeddings, cart_item, remaining_ids, top_k=5)
            for candidate_id, _sim in similar:
                if candidate_id not in scored:
                    candidates.append((menu_by_id[candidate_id], "embedding_fallback"))
                    scored[candidate_id] = 0  # mark seen, keep score at 0 (no co-occurrence)

    # True cold start: empty cart or still nothing found. Fall back to
    # popularity within the restaurant.
    if not candidates:
        popular = sorted(
            menu_items,
            key=lambda item: item_popularity.get(item["id"], 0),
            reverse=True,
        )
        for item in _popularity_fallback(popular, cart_set, MAX_CANDIDATES):
            candidates.append((item, "popularity_fallback"))

    return candidates[:MAX_CANDIDATES]


def _co_occurrence_component(cart_item_ids: list, candidate_id: str, co_occurrence: dict) -> float:
    total = 0
    for cart_item in cart_item_ids:
        total += co_occurrence_score(co_occurrence, cart_item, candidate_id)
    return min(total / CO_OCCURRENCE_NORMALIZATION_CAP, 1.0)


def _personal_affinity_component(candidate_id: str, profile: Optional[dict]) -> float:
    if not profile:
        return 0.0
    favorites = profile.get("favorite_item_ids", [])
    if candidate_id in favorites:
        # Earlier in the favorites list = ordered more often = stronger signal.
        rank = favorites.index(candidate_id)
        return max(1.0 - (rank * 0.25), 0.4)
    return 0.0


def _category_fit_component(candidate: dict, profile: Optional[dict]) -> float:
    if not profile or not profile.get("favorite_category"):
        return 0.0
    return 1.0 if candidate["category"] == profile["favorite_category"] else 0.0


def rank_candidates(
    candidates: list,
    cart_item_ids: list,
    co_occurrence: dict,
    profile: Optional[dict],
) -> list:
    """Score each (item, source) candidate and return UpsellCandidate list
    sorted by EV descending.
    """
    ranked = []
    for candidate, source in candidates:
        co_occ_component = _co_occurrence_component(cart_item_ids, candidate["id"], co_occurrence)
        affinity_component = _personal_affinity_component(candidate["id"], profile)
        category_component = _category_fit_component(candidate, profile)

        p_accept = (
            WEIGHT_CO_OCCURRENCE * co_occ_component
            + WEIGHT_PERSONAL_AFFINITY * affinity_component
            + WEIGHT_CATEGORY_FIT * category_component
        )
        p_accept = max(0.05, min(p_accept, 0.95))  # keep probabilities sane, never 0 or 1

        ev = round(p_accept * candidate["price"], 4)

        ranked.append(
            UpsellCandidate(
                item_id=candidate["id"],
                price=candidate["price"],
                p_accept=round(p_accept, 4),
                ev=ev,
                co_occurrence_component=round(co_occ_component, 4),
                personal_affinity_component=round(affinity_component, 4),
                category_fit_component=round(category_component, 4),
                source=source,
            )
        )

    ranked.sort(key=lambda c: c.ev, reverse=True)
    return ranked


def compute_item_popularity(orders: list) -> dict:
    popularity = {}
    for order in orders:
        for item_id in order["item_ids"]:
            popularity[item_id] = popularity.get(item_id, 0) + 1
    return popularity


def get_upsell_ranking(
    cart_item_ids: list,
    restaurant_id: str,
    menu_items: list,
    co_occurrence: dict,
    embeddings: dict,
    item_popularity: dict,
    profile: Optional[dict] = None,
) -> list:
    """End-to-end: candidates -> ranked EV list. Empty cart is handled by
    generate_candidates falling through to the popularity fallback.
    """
    dietary_restriction = profile.get("dietary_restriction") if profile else None
    candidates = generate_candidates(
        cart_item_ids, restaurant_id, menu_items, co_occurrence, embeddings, item_popularity, dietary_restriction
    )
    return rank_candidates(candidates, cart_item_ids, co_occurrence, profile)
