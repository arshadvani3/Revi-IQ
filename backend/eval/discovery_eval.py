"""Offline eval for cross-restaurant discovery, no UI or LLM calls needed.

Method: for every customer who visits 2 restaurants, hold out their
secondary restaurant, rebuild their taste vector from only the primary
restaurant's orders, and run discovery ranking treating the held-out
restaurant as an unvisited candidate. Check whether it appears in the top-1
or top-3 ranked recommendations. This treats "the customer actually visited
this restaurant" as a proxy for "discovery would have surfaced the right
recommendation" — a real assumption on synthetic, seeded data, not a
production-grade signal. Documented honestly in eval/README.md.
"""

from app.core.discovery import (
    build_all_restaurant_taste_vectors,
    build_customer_taste_vector,
    get_collaborative_score,
    rank_discovery_candidates,
)
from app.core.item_intelligence import build_item_embeddings
from app.core.profiles import build_profiles, load_raw_data
from app.core.upsell import compute_item_popularity

RECALL_K = 3


def evaluate_discovery(data: dict, profiles: dict, embeddings: dict, item_popularity: dict) -> dict:
    customers = data["customers"]
    orders = data["orders"]
    all_restaurant_ids = [r["id"] for r in data["restaurants"]]

    restaurant_taste_vectors = build_all_restaurant_taste_vectors(data["menus"], embeddings, item_popularity)

    orders_by_customer: dict[str, list] = {}
    for order in orders:
        orders_by_customer.setdefault(order["customer_id"], []).append(order)

    two_restaurant_customers = [c for c in customers if len(c.get("visited_restaurants", [])) == 2]

    hits_at_1 = 0
    hits_at_k = 0
    sample_size = 0

    for customer in two_restaurant_customers:
        cid = customer["customer_id"]
        primary, held_out_restaurant = customer["visited_restaurants"]

        # Rebuild taste vector using only orders at the primary restaurant,
        # simulating "as if this customer had never visited the held-out one."
        primary_only_orders = [o for o in orders_by_customer.get(cid, []) if o["restaurant_id"] == primary]
        taste_vector = build_customer_taste_vector(primary_only_orders, embeddings)
        if taste_vector is None:
            continue

        # Build a temporary single-customer taste-vector map for the
        # collaborative signal, reusing every other customer's real vector
        # so the neighbor pool isn't artificially shrunk.
        all_taste_vectors = {
            c["customer_id"]: build_customer_taste_vector(orders_by_customer.get(c["customer_id"], []), embeddings)
            for c in customers
        }
        all_taste_vectors[cid] = taste_vector

        customer_visited_restaurants = {c["customer_id"]: set(c.get("visited_restaurants", [])) for c in customers}
        # Held-out restaurant is, for this eval, treated as unvisited by cid.
        customer_visited_restaurants[cid] = {primary}

        ranked = rank_discovery_candidates(
            customer_id=cid,
            visited_restaurants={primary},
            all_restaurant_ids=all_restaurant_ids,
            customer_taste_vectors=all_taste_vectors,
            restaurant_taste_vectors=restaurant_taste_vectors,
            customer_visited_restaurants=customer_visited_restaurants,
            item_popularity=item_popularity,
            menus=data["menus"],
            home_cluster=customer.get("home_cluster"),
            restaurant_clusters=None,
        )
        if not ranked:
            continue

        sample_size += 1
        ranked_ids = [c.restaurant_id for c in ranked]

        if ranked_ids and ranked_ids[0] == held_out_restaurant:
            hits_at_1 += 1
        if held_out_restaurant in ranked_ids[:RECALL_K]:
            hits_at_k += 1

    if sample_size == 0:
        return {"sample_size": 0, "recall_at_1": 0.0, "recall_at_3": 0.0}

    return {
        "sample_size": sample_size,
        "recall_at_1": round(hits_at_1 / sample_size, 4),
        "recall_at_3": round(hits_at_k / sample_size, 4),
    }


def run() -> dict:
    data = load_raw_data()
    profiles = build_profiles(data)
    embeddings = build_item_embeddings(data["menus"])
    item_popularity = compute_item_popularity(data["orders"])

    return evaluate_discovery(data, profiles, embeddings, item_popularity)


if __name__ == "__main__":
    result = run()
    print(result)
