"""Application state: loads the synthetic dataset, profiles, and item
intelligence once at startup and holds them in memory. No DB needed for
this demo — the whole dataset comfortably fits in memory.
"""

from dataclasses import dataclass, field

from app.core.discovery import build_all_customer_taste_vectors, build_all_restaurant_taste_vectors
from app.core.item_intelligence import build_co_occurrence, build_item_embeddings
from app.core.profiles import build_profiles, load_raw_data
from app.core.upsell import compute_item_popularity
from app.data.menus import RESTAURANT_CLUSTERS


@dataclass
class AppState:
    restaurants: list
    menus: dict
    customers: list
    orders: list
    profiles: dict
    co_occurrence: dict
    embeddings: dict
    item_popularity: dict
    customer_taste_vectors: dict = field(default_factory=dict)
    restaurant_taste_vectors: dict = field(default_factory=dict)
    restaurant_clusters: dict = field(default_factory=dict)
    customer_visited_restaurants: dict = field(default_factory=dict)

    def menu_item(self, item_id: str):
        for items in self.menus.values():
            for item in items:
                if item["id"] == item_id:
                    return item
        return None

    def menu_for_restaurant(self, restaurant_id: str) -> list:
        return self.menus.get(restaurant_id, [])


_state: AppState | None = None


def load_state() -> AppState:
    global _state
    if _state is not None:
        return _state

    data = load_raw_data()
    profiles = build_profiles(data)
    co_occurrence = build_co_occurrence(data["orders"])
    embeddings = build_item_embeddings(data["menus"])
    item_popularity = compute_item_popularity(data["orders"])

    customer_taste_vectors = build_all_customer_taste_vectors(data["orders"], profiles, embeddings)
    restaurant_taste_vectors = build_all_restaurant_taste_vectors(data["menus"], embeddings, item_popularity)
    customer_visited_restaurants = {
        c["customer_id"]: set(c.get("visited_restaurants", [])) for c in data["customers"]
    }

    _state = AppState(
        restaurants=data["restaurants"],
        menus=data["menus"],
        customers=data["customers"],
        orders=data["orders"],
        profiles=profiles,
        co_occurrence=co_occurrence,
        embeddings=embeddings,
        item_popularity=item_popularity,
        customer_taste_vectors=customer_taste_vectors,
        restaurant_taste_vectors=restaurant_taste_vectors,
        restaurant_clusters=RESTAURANT_CLUSTERS,
        customer_visited_restaurants=customer_visited_restaurants,
    )
    return _state


def get_state() -> AppState:
    if _state is None:
        return load_state()
    return _state
