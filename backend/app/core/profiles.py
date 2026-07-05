"""Customer profiling engine — the shared foundation both revenue levers
read from.

For every customer with order history, compute: favorite items, favorite
category, average spend, spend tier, order frequency, recency, a churn_risk
flag relative to their own historical cadence, preferred time of day, and
their most common (home) restaurant.

churn_risk is intentionally relative, not a fixed day count: a customer who
orders weekly and goes quiet for 3 weeks is a much stronger churn signal
than a customer who orders every two months and goes quiet for 3 weeks.
We flag a customer as faded when their current gap since last order is at
least 2.5x their own historical average gap between orders (with a floor of
14 days so infrequent-but-fine customers aren't flagged after one skipped
visit).
"""

from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

SPEND_TIER_THRESHOLDS = {
    "low": 0,      # avg order spend < 6
    "mid": 6,      # 6 <= avg order spend < 10
    "high": 10,    # avg order spend >= 10
}

CHURN_GAP_MULTIPLIER = 2.5
CHURN_MIN_GAP_DAYS = 14

TIME_OF_DAY_BUCKETS = [
    ("morning", 5, 11),
    ("midday", 11, 15),
    ("afternoon", 15, 18),
    ("evening", 18, 23),
]


def _bucket_hour(hour: int) -> str:
    for label, start, end in TIME_OF_DAY_BUCKETS:
        if start <= hour < end:
            return label
    return "late_night"


def _spend_tier(avg_spend: float) -> str:
    if avg_spend >= SPEND_TIER_THRESHOLDS["high"]:
        return "high"
    if avg_spend >= SPEND_TIER_THRESHOLDS["mid"]:
        return "mid"
    return "low"


def load_raw_data(data_dir: Path = DATA_DIR) -> dict:
    import json

    with open(data_dir / "restaurants.json") as f:
        restaurants = json.load(f)
    with open(data_dir / "menus.json") as f:
        menus = json.load(f)
    with open(data_dir / "customers.json") as f:
        customers = json.load(f)
    with open(data_dir / "orders.json") as f:
        orders = json.load(f)
    return {"restaurants": restaurants, "menus": menus, "customers": customers, "orders": orders}


def build_profiles(data: dict, now: Optional[datetime] = None) -> dict:
    """Build a profile dict keyed by customer_id.

    `now` defaults to the timestamp of the most recent order in the dataset
    plus a day, so recency/churn calculations are stable regardless of when
    this function is actually called in real time.
    """
    orders_df = pd.DataFrame(data["orders"])
    orders_df["timestamp"] = pd.to_datetime(orders_df["timestamp"])

    if now is None:
        now = orders_df["timestamp"].max() + pd.Timedelta(days=1)
    else:
        now = pd.Timestamp(now)

    item_by_id = {}
    for rid, items in data["menus"].items():
        for item in items:
            item_by_id[item["id"]] = {**item, "restaurant_id": rid}

    customers_by_id = {c["customer_id"]: c for c in data["customers"]}

    profiles = {}

    for cid, group in orders_df.groupby("customer_id"):
        group = group.sort_values("timestamp")
        customer_meta = customers_by_id.get(cid, {})

        # Item + category frequency across all this customer's orders.
        item_counter = Counter()
        category_counter = Counter()
        restaurant_counter = Counter()
        hour_bucket_counter = Counter()

        for _, row in group.iterrows():
            restaurant_counter[row["restaurant_id"]] += 1
            hour_bucket_counter[_bucket_hour(row["timestamp"].hour)] += 1
            for item_id in row["item_ids"]:
                item_counter[item_id] += 1
                item_meta = item_by_id.get(item_id)
                if item_meta:
                    category_counter[item_meta["category"]] += 1

        num_orders = len(group)
        total_spend = float(group["total"].sum())
        avg_spend = total_spend / num_orders if num_orders else 0.0

        first_order = group["timestamp"].min()
        last_order = group["timestamp"].max()
        span_days = max((last_order - first_order).days, 1)
        orders_per_month = round(num_orders / (span_days / 30.0), 2) if num_orders > 1 else num_orders

        recency_days = (now - last_order).days

        # Average historical gap between consecutive orders, used to make
        # the churn threshold relative to this customer's own cadence.
        if num_orders > 1:
            gaps = group["timestamp"].diff().dropna().dt.total_seconds() / 86400.0
            avg_gap_days = float(gaps.mean())
        else:
            avg_gap_days = float(span_days)

        churn_threshold = max(avg_gap_days * CHURN_GAP_MULTIPLIER, CHURN_MIN_GAP_DAYS)
        churn_risk = recency_days >= churn_threshold

        favorite_items = [item_id for item_id, _ in item_counter.most_common(3)]
        favorite_category = category_counter.most_common(1)[0][0] if category_counter else None
        home_restaurant = restaurant_counter.most_common(1)[0][0] if restaurant_counter else customer_meta.get("home_restaurant")
        preferred_time_of_day = hour_bucket_counter.most_common(1)[0][0] if hour_bucket_counter else None

        # value_at_risk: how much revenue is plausibly walking away if this
        # customer doesn't come back. Historical spend scaled by how
        # "repeat" they were (more orders -> more confidence they'd have
        # kept ordering had they not faded).
        repeat_likelihood = min(num_orders / 10.0, 1.0)
        value_at_risk = round(total_spend * repeat_likelihood, 2)

        profiles[cid] = {
            "customer_id": cid,
            "name": customer_meta.get("name", cid),
            "num_orders": num_orders,
            "total_spend": round(total_spend, 2),
            "avg_spend": round(avg_spend, 2),
            "spend_tier": _spend_tier(avg_spend),
            "orders_per_month": orders_per_month,
            "recency_days": recency_days,
            "avg_gap_days": round(avg_gap_days, 1),
            "churn_risk": bool(churn_risk),
            "value_at_risk": value_at_risk,
            "favorite_item_ids": favorite_items,
            "favorite_category": favorite_category,
            "home_restaurant": home_restaurant,
            "preferred_time_of_day": preferred_time_of_day,
            "first_order_at": first_order.isoformat(),
            "last_order_at": last_order.isoformat(),
            "home_cluster": customer_meta.get("home_cluster"),
            "visited_restaurants": customer_meta.get("visited_restaurants", []),
            "dietary_restriction": customer_meta.get("dietary_restriction"),
        }

    return profiles


def load_profiles(data_dir: Path = DATA_DIR) -> dict:
    data = load_raw_data(data_dir)
    return build_profiles(data)


if __name__ == "__main__":
    data = load_raw_data()
    profiles = build_profiles(data)
    print(f"Built {len(profiles)} profiles")
