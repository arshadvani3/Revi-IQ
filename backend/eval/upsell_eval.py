"""Offline eval for the kiosk upsell recommender, no UI or LLM calls needed.

Method: for every historical order with 2+ items, hold out the last item
and feed the rest of the cart back into the same ranking function the API
uses. Check whether the held-out item is the #1 ranked candidate (a "hit",
recall@1) or anywhere in the top 3 (recall@3). This treats "the customer
actually ordered this alongside the rest of their cart" as a proxy for
"the customer would have accepted this as an upsell" — a real assumption,
not ground truth, documented honestly in eval/README.md.
"""

from app.core.item_intelligence import build_co_occurrence, build_item_embeddings
from app.core.profiles import build_profiles, load_raw_data
from app.core.upsell import compute_item_popularity, get_upsell_ranking

RECALL_K = 3


def evaluate_upsell(data: dict, profiles: dict, co_occurrence: dict, embeddings: dict, item_popularity: dict) -> dict:
    menus_by_restaurant = data["menus"]
    orders = data["orders"]

    hits_at_1 = 0
    hits_at_k = 0
    ev_sum = 0.0
    sample_size = 0

    for order in orders:
        item_ids = order["item_ids"]
        if len(item_ids) < 2:
            continue

        held_out = item_ids[-1]
        remaining_cart = item_ids[:-1]
        restaurant_id = order["restaurant_id"]
        menu_items = menus_by_restaurant.get(restaurant_id, [])

        profile = profiles.get(order["customer_id"])

        ranked = get_upsell_ranking(
            cart_item_ids=remaining_cart,
            restaurant_id=restaurant_id,
            menu_items=menu_items,
            co_occurrence=co_occurrence,
            embeddings=embeddings,
            item_popularity=item_popularity,
            profile=profile,
        )
        if not ranked:
            continue

        sample_size += 1
        ranked_ids = [c.item_id for c in ranked]

        if ranked_ids and ranked_ids[0] == held_out:
            hits_at_1 += 1
        if held_out in ranked_ids[:RECALL_K]:
            hits_at_k += 1

        ev_sum += ranked[0].ev

    if sample_size == 0:
        return {"sample_size": 0, "hit_rate_at_1": 0.0, "recall_at_3": 0.0, "avg_ev": 0.0}

    return {
        "sample_size": sample_size,
        "hit_rate_at_1": round(hits_at_1 / sample_size, 4),
        "recall_at_3": round(hits_at_k / sample_size, 4),
        "avg_ev": round(ev_sum / sample_size, 4),
    }


def run() -> dict:
    data = load_raw_data()
    profiles = build_profiles(data)
    co_occurrence = build_co_occurrence(data["orders"])
    embeddings = build_item_embeddings(data["menus"])
    item_popularity = compute_item_popularity(data["orders"])

    return evaluate_upsell(data, profiles, co_occurrence, embeddings, item_popularity)


if __name__ == "__main__":
    result = run()
    print(result)
