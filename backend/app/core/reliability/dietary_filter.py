"""Dietary/allergen hard filter, shared by upsell and discovery.

A customer with a known dietary_restriction (e.g. "contains-nuts") must
never be recommended an item carrying that tag, no matter how strong the
co-occurrence or similarity signal is. This is a hard pre-ranking filter,
real code that runs before scoring, not a prompt instruction the LLM could
ignore or an after-the-fact deprioritization.
"""

from typing import Optional


def filter_items_by_dietary_restriction(items: list[dict], dietary_restriction: Optional[str]) -> list[dict]:
    """Drop any item whose dietary_tags contains the customer's restriction.
    No-op if the customer has no restriction on file.
    """
    if not dietary_restriction:
        return items
    return [item for item in items if dietary_restriction not in item.get("dietary_tags", [])]
