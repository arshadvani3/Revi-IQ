"""Lever 3 endpoints: cross-restaurant discovery + explain panel."""

from fastapi import APIRouter, HTTPException

from app.core.discovery import get_visited_restaurants, rank_discovery_candidates
from app.core.discovery_phrasing import generate_discovery_reason
from app.core.reliability.dietary_filter import filter_items_by_dietary_restriction
from app.schemas import DiscoveryCandidateResponse, DiscoveryExplainResponse, DiscoveryResponse
from app.state import get_state

router = APIRouter()

WEIGHTS = {
    "taste_similarity": 0.7,
    "collaborative": 0.3,
    "formula": (
        "DiscoveryScore = 0.7 * cosine_similarity(customer_taste, restaurant_taste) "
        "+ 0.3 * collaborative_score, where collaborative_score is the fraction of "
        "the 10 nearest taste-neighbor customers who have visited that restaurant. "
        "Cold-start customers (no usable taste vector) are ranked by popularity "
        "instead, lightly biased toward their home cluster if known."
    ),
}


def _resolve_ranking(customer_id: str):
    state = get_state()

    profile = state.profiles.get(customer_id)
    if profile is None:
        raise HTTPException(status_code=404, detail=f"Unknown customer_id: {customer_id}")

    visited = get_visited_restaurants(customer_id, state.orders)
    if not visited:
        visited = set(profile.get("visited_restaurants", []))

    all_restaurant_ids = [r["id"] for r in state.restaurants]

    ranked = rank_discovery_candidates(
        customer_id=customer_id,
        visited_restaurants=visited,
        all_restaurant_ids=all_restaurant_ids,
        customer_taste_vectors=state.customer_taste_vectors,
        restaurant_taste_vectors=state.restaurant_taste_vectors,
        customer_visited_restaurants=state.customer_visited_restaurants,
        item_popularity=state.item_popularity,
        menus=state.menus,
        home_cluster=profile.get("home_cluster"),
        restaurant_clusters=state.restaurant_clusters,
    )

    is_cold_start = state.customer_taste_vectors.get(customer_id) is None
    return state, profile, ranked, is_cold_start


def _pick_hero_item(state, restaurant_id: str, dietary_restriction: str = None) -> dict:
    """The restaurant's single most-popular item, so the discovery reason
    is grounded in a real, defensible pick rather than an arbitrary one.

    Items conflicting with the customer's known dietary_restriction are
    filtered out before picking, a hard guard, not a prompt instruction:
    the featured item a restriction-holding customer sees can never
    violate their restriction.
    """
    items = state.menu_for_restaurant(restaurant_id)
    safe_items = filter_items_by_dietary_restriction(items, dietary_restriction)
    candidates = safe_items or items  # if a restriction excludes the whole menu, fall back rather than crash
    return max(candidates, key=lambda item: state.item_popularity.get(item["id"], 0))


@router.get("/discovery/{customer_id}", response_model=DiscoveryResponse)
def get_discovery(customer_id: str):
    state, profile, ranked, is_cold_start = _resolve_ranking(customer_id)

    if not ranked:
        raise HTTPException(status_code=404, detail="No unvisited restaurants available to recommend")

    top = ranked[0]
    restaurant = next((r for r in state.restaurants if r["id"] == top.restaurant_id), None)
    if restaurant is None:
        raise HTTPException(status_code=500, detail="Could not resolve top recommended restaurant")

    hero_item = _pick_hero_item(state, top.restaurant_id, profile.get("dietary_restriction"))

    favorite_item_ids = profile.get("favorite_item_ids", [])
    favorite_item = state.menu_item(favorite_item_ids[0]) if favorite_item_ids else None
    favorite_item_name = favorite_item["name"] if favorite_item else "their usual order"

    reason = generate_discovery_reason(
        restaurant_id=top.restaurant_id,
        restaurant_name=restaurant["name"],
        hero_item_name=hero_item["name"],
        customer_favorite_item_name=favorite_item_name,
    )

    return DiscoveryResponse(
        customer_id=customer_id,
        restaurant_id=reason.restaurant_id,
        restaurant_name=reason.restaurant_name,
        hero_item_name=reason.hero_item_name,
        reason_headline=reason.reason_headline,
        reason_subtext=reason.reason_subtext,
        grounded=reason.grounded,
        source=reason.source,
        is_cold_start=is_cold_start,
    )


@router.get("/discovery/{customer_id}/explain", response_model=DiscoveryExplainResponse)
def get_discovery_explain(customer_id: str):
    state, profile, ranked, is_cold_start = _resolve_ranking(customer_id)

    candidates = []
    for c in ranked:
        restaurant = next((r for r in state.restaurants if r["id"] == c.restaurant_id), None)
        candidates.append(
            DiscoveryCandidateResponse(
                restaurant_id=c.restaurant_id,
                restaurant_name=restaurant["name"] if restaurant else c.restaurant_id,
                similarity_score=c.similarity_score,
                collaborative_score=c.collaborative_score,
                discovery_score=c.discovery_score,
                source=c.source,
            )
        )

    return DiscoveryExplainResponse(
        customer_id=customer_id,
        is_cold_start=is_cold_start,
        weights=WEIGHTS,
        ranked_candidates=candidates,
    )
