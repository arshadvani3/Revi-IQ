"""Natural language search over the faded-customer list.

The LLM's only job is to translate a plain-English query into a structured
filter (category, restaurant, numeric thresholds). It never sees or touches
customer data directly, and it never picks which customers match: the
actual filtering runs as real Python code in `apply_filter` below. This
keeps the same discipline as the other two LLM integrations: the model
proposes structure, code executes it, so there's nothing for the model to
hallucinate a result out of.
"""

from dataclasses import dataclass, field
from typing import Optional

from app.core.llm_client import call_json

TEMPERATURE = 0.0

SYSTEM_PROMPT_TEMPLATE = """You translate a restaurant owner's plain-English question about faded
customers into a structured filter. You do not answer the question yourself and you must never
invent customer names or data. You only choose filter parameters from the allowed values below.

Allowed categories: {categories}
Allowed restaurant ids: {restaurant_ids}
Allowed spend tiers: low, mid, high

Respond with strict JSON matching this shape. Omit any key you have no basis for from the query,
or set it to null:
{{
  "favorite_category": string or null, one of the allowed categories,
  "home_restaurant": string or null, one of the allowed restaurant ids,
  "spend_tier": string or null, one of the allowed spend tiers,
  "min_recency_days": number or null, minimum days since last order,
  "max_recency_days": number or null, maximum days since last order,
  "min_value_at_risk": number or null, minimum value at risk in dollars,
  "sort_by": one of "value_at_risk", "recency_days", "num_orders", default "value_at_risk"
}}
"""


@dataclass
class ChurnFilter:
    favorite_category: Optional[str] = None
    home_restaurant: Optional[str] = None
    spend_tier: Optional[str] = None
    min_recency_days: Optional[float] = None
    max_recency_days: Optional[float] = None
    min_value_at_risk: Optional[float] = None
    sort_by: str = "value_at_risk"


def parse_query(query: str, categories: list[str], restaurant_ids: list[str]) -> ChurnFilter:
    """Call the LLM to translate `query` into a ChurnFilter. Any field the
    model returns that isn't in the allowed set is dropped, not trusted, so
    a hallucinated category/restaurant can't silently corrupt the filter.
    """
    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(
        categories=", ".join(categories),
        restaurant_ids=", ".join(restaurant_ids),
    )

    try:
        result = call_json(system_prompt, query, temperature=TEMPERATURE, max_tokens=200)
    except Exception:
        return ChurnFilter()

    favorite_category = result.get("favorite_category")
    if favorite_category not in categories:
        favorite_category = None

    home_restaurant = result.get("home_restaurant")
    if home_restaurant not in restaurant_ids:
        home_restaurant = None

    spend_tier = result.get("spend_tier")
    if spend_tier not in ("low", "mid", "high"):
        spend_tier = None

    sort_by = result.get("sort_by")
    if sort_by not in ("value_at_risk", "recency_days", "num_orders"):
        sort_by = "value_at_risk"

    def _safe_number(value):
        if isinstance(value, (int, float)):
            return float(value)
        return None

    return ChurnFilter(
        favorite_category=favorite_category,
        home_restaurant=home_restaurant,
        spend_tier=spend_tier,
        min_recency_days=_safe_number(result.get("min_recency_days")),
        max_recency_days=_safe_number(result.get("max_recency_days")),
        min_value_at_risk=_safe_number(result.get("min_value_at_risk")),
        sort_by=sort_by,
    )


def _annotate_matched_item(customer: dict, item_to_category: dict, favorite_category: Optional[str]) -> dict:
    """Attach matched_item_name/matched_category so the UI can show *why*
    a customer matched a category search, instead of always showing their
    single most-ordered item regardless of which favorite actually matched.
    Falls back to the top favorite when there's no active category filter.
    """
    annotated = dict(customer)
    names = customer["favorite_item_names"]

    if favorite_category:
        matched_name = next(
            (name for name in names if item_to_category.get(name) == favorite_category),
            None,
        )
        if matched_name:
            annotated["matched_item_name"] = matched_name
            annotated["matched_category"] = favorite_category
            return annotated

    if names:
        annotated["matched_item_name"] = names[0]
        annotated["matched_category"] = item_to_category.get(names[0])
    return annotated


def apply_filter(churn_items: list[dict], item_to_category: dict, filt: ChurnFilter) -> list[dict]:
    """Apply a ChurnFilter to an already-computed list of churn-list dicts
    (the same shape returned by GET /churn/list). Pure filtering/sorting,
    no LLM involved, so results are always a subset of real data.
    """
    results = list(churn_items)

    if filt.home_restaurant:
        results = [c for c in results if c["home_restaurant"] == filt.home_restaurant]

    if filt.spend_tier:
        results = [c for c in results if c["spend_tier"] == filt.spend_tier]

    if filt.min_recency_days is not None:
        results = [c for c in results if c["recency_days"] >= filt.min_recency_days]

    if filt.max_recency_days is not None:
        results = [c for c in results if c["recency_days"] <= filt.max_recency_days]

    if filt.min_value_at_risk is not None:
        results = [c for c in results if c["value_at_risk"] >= filt.min_value_at_risk]

    if filt.favorite_category:
        def matches_category(customer):
            for name in customer["favorite_item_names"]:
                if item_to_category.get(name) == filt.favorite_category:
                    return True
            return False

        results = [c for c in results if matches_category(c)]

    reverse = filt.sort_by != "recency_days"
    results.sort(key=lambda c: c[filt.sort_by], reverse=reverse)

    return [_annotate_matched_item(c, item_to_category, filt.favorite_category) for c in results]
