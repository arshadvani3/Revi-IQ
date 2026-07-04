"""Lever 2 segment + offer logic: rank faded customers by value-at-risk and
pick a discount tier. Rule-based and documented, not a black box.
"""

from dataclasses import dataclass

# Discount tiers by value-at-risk bracket. Rule-based on purpose: a $300
# value-at-risk customer justifies a real discount to win back; a $5
# one-timer does not get 25% off, that's margin given away for nothing.
OFFER_TIERS = [
    {"tier": "high", "min_value_at_risk": 150.0, "discount_pct": 20, "label": "20% off your next order"},
    {"tier": "mid", "min_value_at_risk": 60.0, "discount_pct": 15, "label": "15% off your next order"},
    {"tier": "low", "min_value_at_risk": 20.0, "discount_pct": 10, "label": "10% off your next order"},
    {"tier": "minimal", "min_value_at_risk": 0.0, "discount_pct": 5, "label": "A free topping/side on your next visit"},
]


@dataclass
class Offer:
    tier: str
    discount_pct: int
    label: str


def pick_offer(value_at_risk: float) -> Offer:
    for tier in OFFER_TIERS:
        if value_at_risk >= tier["min_value_at_risk"]:
            return Offer(tier=tier["tier"], discount_pct=tier["discount_pct"], label=tier["label"])
    return Offer(**{k: v for k, v in OFFER_TIERS[-1].items() if k != "min_value_at_risk"})


def get_faded_customers(profiles: dict) -> list:
    """Return churn_risk profiles sorted by value_at_risk descending."""
    faded = [p for p in profiles.values() if p["churn_risk"]]
    faded.sort(key=lambda p: p["value_at_risk"], reverse=True)
    return faded
