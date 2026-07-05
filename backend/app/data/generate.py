"""Seeded synthetic data generator for Revi IQ.

Produces restaurants, menus, customers, and order histories with realistic
patterns baked in: regulars vs one-timers, favorite-item clustering, item
co-occurrence pairs, time-of-day patterns, and a labeled subset of "faded"
customers for the win-back lever to find.

Run directly to (re)generate the CSV/JSON files under backend/data/.
Deterministic: same seed -> same output, every run.
"""

import json
import random
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path

from app.data.menus import MENUS, RESTAURANT_CLUSTERS, RESTAURANTS

SEED = 42
NUM_CUSTOMERS = 400
SIM_DAYS = 182  # ~6 months
DATA_DIR = Path(__file__).resolve().parents[2] / "data"

# Dietary restrictions assigned to a subset of customers, drawn from the same
# tag vocabulary as menu item dietary_tags. ~10% of customers get one.
DIETARY_RESTRICTIONS = ["vegetarian", "contains-nuts", "contains-dairy", "gluten-free"]
DIETARY_RESTRICTION_RATE = 0.10

# Weighted so "savory" (2 restaurants) and "sweet" (2 restaurants) get most
# customers, "light" (1 restaurant) gets a smaller share, roughly
# proportional to restaurant count per cluster.
CLUSTER_WEIGHTS = {"savory": 0.4, "sweet": 0.4, "light": 0.2}

# Share of customers who patronize a second restaurant within their home
# cluster (taste-clustered, never cross-cluster) vs. staying single-restaurant.
SECOND_RESTAURANT_RATE = 0.30
PRIMARY_RESTAURANT_ORDER_SHARE = 0.75  # when a customer has 2 restaurants

FIRST_NAMES = [
    "Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Jamie", "Avery",
    "Quinn", "Peyton", "Sam", "Drew", "Reese", "Skyler", "Rowan", "Emerson",
    "Blake", "Cameron", "Dakota", "Harper", "Hayden", "Kendall", "Logan",
    "Parker", "Sage", "Charlie", "Elliot", "Finley", "Micah", "Noa",
    "Ariana", "Diego", "Priya", "Wei", "Fatima", "Lucas", "Sofia", "Kenji",
    "Maria", "Omar", "Yuki", "Elena", "Carlos", "Aisha", "Ivan", "Grace",
    "Malik", "Nadia", "Hiro", "Zoe",
]
LAST_INITIALS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

# "Pairing" bonus items per restaurant: (anchor_item_id, partner_item_id, weight)
# These are the realistic co-occurrence patterns baked into the sim, e.g.
# tacos + horchata, coffee + pastry, burger + fries.
PAIRINGS = {
    "taco_truck": [
        ("tt_al_pastor", "tt_horchata", 3.0),
        ("tt_al_pastor", "tt_agua_fresca", 1.5),
        ("tt_carnitas", "tt_horchata", 2.5),
        ("tt_carne_asada", "tt_jarritos", 2.0),
        ("tt_burrito", "tt_jarritos", 2.0),
        ("tt_veggie", "tt_agua_fresca", 1.5),
        ("tt_al_pastor", "tt_chips_guac", 2.0),
        ("tt_carnitas", "tt_elote", 1.5),
        ("tt_burrito", "tt_churro", 1.2),
    ],
    "boba_shop": [
        ("bb_classic_milk", "bb_extra_boba", 2.5),
        ("bb_taro", "bb_pudding", 2.0),
        ("bb_brown_sugar", "bb_extra_boba", 2.5),
        ("bb_thai", "bb_extra_boba", 2.0),
        ("bb_mango_green", "bb_popping_boba", 2.2),
        ("bb_lychee", "bb_popping_boba", 2.0),
    ],
    "burger_joint": [
        ("pw_classic", "pw_fries", 3.0),
        ("pw_cheese", "pw_fries", 3.0),
        ("pw_bacon", "pw_fries", 2.8),
        ("pw_chicken_sandwich", "pw_fries", 2.5),
        ("pw_classic", "pw_shake", 1.8),
        ("pw_bacon", "pw_onion_rings", 1.5),
        ("pw_veggie", "pw_side_salad", 1.3),
    ],
    "poke_bowl": [
        ("ab_ahi_classic", "ab_miso_soup", 1.8),
        ("ab_salmon", "ab_edamame", 1.8),
        ("ab_spicy_tuna", "ab_seaweed_salad", 1.6),
        ("ab_ahi_classic", "ab_green_tea", 1.5),
        ("ab_tofu", "ab_edamame", 1.5),
        ("ab_salmon", "ab_mochi", 1.2),
    ],
    "coffee_cart": [
        ("dg_latte", "dg_croissant", 2.5),
        ("dg_cappuccino", "dg_muffin", 2.2),
        ("dg_drip", "dg_muffin", 1.8),
        ("dg_cold_brew", "dg_bagel", 1.6),
        ("dg_mocha", "dg_croissant", 2.0),
        ("dg_chai", "dg_bagel", 1.5),
    ],
}

# Time-of-day windows restaurants skew toward (hour ranges, weighted).
# Coffee cart skews AM, boba/poke skew lunch/afternoon, burgers/tacos skew
# lunch through dinner.
TIME_WINDOWS = {
    "coffee_cart": [(6, 10, 5.0), (10, 12, 2.0), (12, 17, 1.0), (17, 21, 0.3)],
    "boba_shop": [(6, 10, 0.5), (10, 12, 1.5), (12, 17, 4.0), (17, 21, 2.5)],
    "taco_truck": [(6, 10, 0.2), (10, 12, 1.5), (12, 17, 3.0), (17, 21, 3.5)],
    "burger_joint": [(6, 10, 0.1), (10, 12, 1.0), (12, 17, 3.0), (17, 21, 4.0)],
    "poke_bowl": [(6, 10, 0.1), (10, 12, 1.5), (12, 17, 4.0), (17, 21, 2.5)],
}


@dataclass
class CustomerArchetype:
    customer_id: str
    name: str
    home_restaurant: str
    archetype: str  # "regular" | "occasional" | "one_timer" | "faded_regular"
    num_orders: int
    favorite_item_ids: list
    home_cluster: str
    visited_restaurants: list  # 1-2 restaurant ids, always within home_cluster
    dietary_restriction: str = None


def _weighted_choice(rng: random.Random, options, weights):
    return rng.choices(options, weights=weights, k=1)[0]


def _pick_time_of_day(rng: random.Random, restaurant_id: str) -> tuple:
    windows = TIME_WINDOWS[restaurant_id]
    starts = [w[0] for w in windows]
    ends = [w[1] for w in windows]
    weights = [w[2] for w in windows]
    idx = rng.choices(range(len(windows)), weights=weights, k=1)[0]
    hour = rng.randint(starts[idx], ends[idx] - 1)
    minute = rng.randint(0, 59)
    return hour, minute


def _build_item_index():
    item_by_id = {}
    for rid, items in MENUS.items():
        for item in items:
            item_by_id[item["id"]] = {**item, "restaurant_id": rid}
    return item_by_id


ITEM_BY_ID = _build_item_index()


def _pick_cart(rng: random.Random, restaurant_id: str, favorite_item_ids: list) -> list:
    """Build a realistic cart: an anchor item (biased toward favorites),
    optionally a paired item per the co-occurrence table, occasionally a
    third impulse item.
    """
    menu_ids = [it["id"] for it in MENUS[restaurant_id]]
    restaurant_favs = [f for f in favorite_item_ids if f in menu_ids]

    if restaurant_favs and rng.random() < 0.7:
        anchor = rng.choice(restaurant_favs)
    else:
        anchor = rng.choice(menu_ids)

    cart = [anchor]

    pairings = PAIRINGS.get(restaurant_id, [])
    pair_options = [p for p in pairings if p[0] == anchor]
    if pair_options and rng.random() < 0.55:
        partner_id = _weighted_choice(
            rng, [p[1] for p in pair_options], [p[2] for p in pair_options]
        )
        if partner_id not in cart:
            cart.append(partner_id)

    if rng.random() < 0.15:
        extra = rng.choice(menu_ids)
        if extra not in cart:
            cart.append(extra)

    return cart


def _assign_cluster_and_restaurants(rng: random.Random) -> tuple:
    """Pick a home taste cluster, then 1-2 restaurants within that cluster
    only. This is what makes customer visit patterns sparse and taste-
    clustered rather than uniform across the whole network: a savory-cluster
    customer never visits boba_shop or coffee_cart, so there's a genuine
    unvisited-but-similar restaurant for the discovery lever to recommend.
    """
    clusters = list(CLUSTER_WEIGHTS.keys())
    weights = list(CLUSTER_WEIGHTS.values())
    cluster = rng.choices(clusters, weights=weights, k=1)[0]

    cluster_restaurants = RESTAURANT_CLUSTERS[cluster]
    primary = rng.choice(cluster_restaurants)

    visited = [primary]
    if len(cluster_restaurants) > 1 and rng.random() < SECOND_RESTAURANT_RATE:
        remaining = [r for r in cluster_restaurants if r != primary]
        visited.append(rng.choice(remaining))

    return cluster, visited


def _pick_restaurant_for_order(rng: random.Random, visited_restaurants: list) -> str:
    """Choose which of the customer's 1-2 visited restaurants this order is
    at. No visits outside this set: the old "15% uniform random any
    restaurant" branch is gone, since that was diluting the taste-clustered
    signal discovery depends on.
    """
    if len(visited_restaurants) == 1:
        return visited_restaurants[0]
    return _weighted_choice(
        rng, visited_restaurants, [PRIMARY_RESTAURANT_ORDER_SHARE, 1 - PRIMARY_RESTAURANT_ORDER_SHARE]
    )


def _assign_archetype(rng: random.Random) -> tuple:
    """Return (archetype, num_orders). Distribution:
    - 15% regulars (15-40 orders, still active)
    - 20% faded regulars (10-30 orders, but none recently -> churn target)
    - 40% occasional (3-14 orders)
    - 25% one-timers (1-2 orders)
    """
    roll = rng.random()
    if roll < 0.15:
        return "regular", rng.randint(15, 40)
    elif roll < 0.35:
        return "faded_regular", rng.randint(10, 30)
    elif roll < 0.75:
        return "occasional", rng.randint(3, 14)
    else:
        return "one_timer", rng.randint(1, 2)


def generate(seed: int = SEED, num_customers: int = NUM_CUSTOMERS, sim_days: int = SIM_DAYS):
    rng = random.Random(seed)
    now = datetime(2026, 7, 3, 12, 0, 0)  # fixed "today" for determinism
    sim_start = now - timedelta(days=sim_days)

    customers = []
    orders = []
    order_seq = 0

    for i in range(num_customers):
        cid = f"cust_{i:04d}"
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_INITIALS)}."
        home_cluster, visited_restaurants = _assign_cluster_and_restaurants(rng)
        home_restaurant = visited_restaurants[0]
        archetype, num_orders = _assign_archetype(rng)

        menu_ids = [it["id"] for it in MENUS[home_restaurant]]
        num_favs = rng.randint(1, 3)
        favorite_item_ids = rng.sample(menu_ids, min(num_favs, len(menu_ids)))

        dietary_restriction = None
        if rng.random() < DIETARY_RESTRICTION_RATE:
            dietary_restriction = rng.choice(DIETARY_RESTRICTIONS)

        customers.append(
            CustomerArchetype(
                customer_id=cid,
                name=name,
                home_restaurant=home_restaurant,
                archetype=archetype,
                num_orders=num_orders,
                favorite_item_ids=favorite_item_ids,
                home_cluster=home_cluster,
                visited_restaurants=visited_restaurants,
                dietary_restriction=dietary_restriction,
            )
        )

        # Determine order timestamps for this customer.
        if archetype == "faded_regular":
            # All orders happen in the first 2/3 of the window, then nothing.
            # Guarantees a real recency gap relative to their own cadence.
            active_window_end = sim_start + timedelta(days=int(sim_days * 0.6))
            span_days = max((active_window_end - sim_start).days, 1)
            order_days = sorted(rng.uniform(0, span_days) for _ in range(num_orders))
            order_times = [sim_start + timedelta(days=d) for d in order_days]
        else:
            order_days = sorted(rng.uniform(0, sim_days) for _ in range(num_orders))
            order_times = [sim_start + timedelta(days=d) for d in order_days]

        for ts in order_times:
            restaurant_id = _pick_restaurant_for_order(rng, visited_restaurants)
            hour, minute = _pick_time_of_day(rng, restaurant_id)
            order_ts = ts.replace(hour=hour, minute=minute, second=0, microsecond=0)

            cart_item_ids = _pick_cart(
                rng,
                restaurant_id,
                favorite_item_ids if restaurant_id == home_restaurant else [],
            )
            total = round(sum(ITEM_BY_ID[iid]["price"] for iid in cart_item_ids), 2)

            order_seq += 1
            orders.append(
                {
                    "order_id": f"ord_{order_seq:06d}",
                    "customer_id": cid,
                    "restaurant_id": restaurant_id,
                    "timestamp": order_ts.isoformat(),
                    "item_ids": cart_item_ids,
                    "total": total,
                }
            )

    orders.sort(key=lambda o: o["timestamp"])

    return {
        "generated_at": now.isoformat(),
        "seed": seed,
        "restaurants": RESTAURANTS,
        "menus": MENUS,
        "customers": [asdict(c) for c in customers],
        "orders": orders,
    }


def write_data(output_dir: Path = DATA_DIR):
    output_dir.mkdir(parents=True, exist_ok=True)
    dataset = generate()

    with open(output_dir / "restaurants.json", "w") as f:
        json.dump(dataset["restaurants"], f, indent=2)

    with open(output_dir / "menus.json", "w") as f:
        json.dump(dataset["menus"], f, indent=2)

    with open(output_dir / "customers.json", "w") as f:
        json.dump(dataset["customers"], f, indent=2)

    with open(output_dir / "orders.json", "w") as f:
        json.dump(dataset["orders"], f, indent=2)

    with open(output_dir / "meta.json", "w") as f:
        json.dump({"generated_at": dataset["generated_at"], "seed": dataset["seed"]}, f, indent=2)

    print(f"Wrote {len(dataset['customers'])} customers, {len(dataset['orders'])} orders to {output_dir}")
    return dataset


if __name__ == "__main__":
    write_data()
