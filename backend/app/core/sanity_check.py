"""Phase 1 verification script.

Dumps a handful of profiles and co-occurrence pairs so we can eyeball that
the synthetic data + profiling engine produce realistic patterns:
- a regular has high frequency and clear favorites
- a faded customer is flagged churn_risk
- a one-timer looks like a one-timer
- co-occurrence surfaces sensible pairs (tacos + horchata, burger + fries, etc.)
"""

import json
from collections import Counter

from app.core.item_intelligence import build_co_occurrence
from app.core.profiles import load_raw_data, build_profiles

ITEM_NAME_LOOKUP = {}


def _name(item_id: str) -> str:
    return ITEM_NAME_LOOKUP.get(item_id, item_id)


def main():
    data = load_raw_data()
    global ITEM_NAME_LOOKUP
    for items in data["menus"].values():
        for item in items:
            ITEM_NAME_LOOKUP[item["id"]] = item["name"]

    profiles = build_profiles(data)
    customers_by_id = {c["customer_id"]: c for c in data["customers"]}

    print("=" * 70)
    print("ARCHETYPE DISTRIBUTION (from generator)")
    print("=" * 70)
    print(Counter(c["archetype"] for c in data["customers"]))

    print()
    print("=" * 70)
    print("CHURN_RISK FLAG RATE BY ARCHETYPE (profiling engine output)")
    print("=" * 70)
    by_archetype = Counter()
    flagged_by_archetype = Counter()
    for cid, profile in profiles.items():
        archetype = customers_by_id[cid]["archetype"]
        by_archetype[archetype] += 1
        if profile["churn_risk"]:
            flagged_by_archetype[archetype] += 1
    for archetype, total in by_archetype.items():
        flagged = flagged_by_archetype[archetype]
        print(f"  {archetype:15s}: {flagged:3d}/{total:3d} flagged churn_risk ({100*flagged/total:.0f}%)")

    print()
    print("=" * 70)
    print("SAMPLE: a REGULAR customer")
    print("=" * 70)
    regular_id = next(cid for cid, c in customers_by_id.items() if c["archetype"] == "regular")
    _print_profile(profiles[regular_id])

    print()
    print("=" * 70)
    print("SAMPLE: a FADED_REGULAR customer (should be churn_risk=True)")
    print("=" * 70)
    faded_id = next(cid for cid, c in customers_by_id.items() if c["archetype"] == "faded_regular")
    _print_profile(profiles[faded_id])

    print()
    print("=" * 70)
    print("SAMPLE: a ONE_TIMER customer")
    print("=" * 70)
    one_timer_id = next(cid for cid, c in customers_by_id.items() if c["archetype"] == "one_timer")
    _print_profile(profiles[one_timer_id])

    print()
    print("=" * 70)
    print("CO-OCCURRENCE: top pairs per restaurant (sanity: should match baked-in pairings)")
    print("=" * 70)
    co_occ = build_co_occurrence(data["orders"])
    seen_pairs = set()
    pairs = []
    for item_id, partners in co_occ.items():
        for partner_id, count in partners.items():
            pair_key = tuple(sorted([item_id, partner_id]))
            if pair_key in seen_pairs:
                continue
            seen_pairs.add(pair_key)
            pairs.append((count, item_id, partner_id))
    pairs.sort(reverse=True)
    for count, a, b in pairs[:12]:
        print(f"  {count:4d}x  {_name(a):28s} + {_name(b)}")

    print()
    print("=" * 70)
    print("VALUE AT RISK: top 5 faded customers by value-at-risk (win-back target list preview)")
    print("=" * 70)
    faded = [p for p in profiles.values() if p["churn_risk"]]
    faded.sort(key=lambda p: p["value_at_risk"], reverse=True)
    for p in faded[:5]:
        print(
            f"  {p['name']:15s} value_at_risk=${p['value_at_risk']:7.2f}  "
            f"recency={p['recency_days']:3d}d  orders={p['num_orders']:3d}  "
            f"fav={_name(p['favorite_item_ids'][0]) if p['favorite_item_ids'] else 'n/a'}"
        )

    print()
    print(f"Total profiles: {len(profiles)}  |  Flagged churn_risk: {len(faded)}")


def _print_profile(p: dict):
    print(json.dumps(
        {**p, "favorite_item_ids": [_name(i) for i in p["favorite_item_ids"]]},
        indent=2,
    ))


if __name__ == "__main__":
    main()
