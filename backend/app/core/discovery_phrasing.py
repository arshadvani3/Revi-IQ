"""LLM phrasing for the discovery "why you'd love this restaurant" line,
with the same grounding discipline as upsell_phrasing.py and campaign.py.

The LLM's only job is to phrase a short, warm reason for a restaurant pick
already chosen algorithmically (see discovery.py). It must only reference
the customer's real favorite item and the recommended restaurant's real
hero item, never invent other restaurants or menu items.
"""

from dataclasses import dataclass

from app.core.llm_client import call_json
from app.core.reliability.grounding import GroundingSpec, validate

TEMPERATURE = 0.4

SYSTEM_PROMPT = """You are writing a short "why you'd love this restaurant" line for a
diner discovery feed. You will be given: the customer's real favorite item from a
restaurant they already visit, the recommended restaurant's name, and a hero item from
that restaurant's real menu.

Rules:
- Only reference the favorite item and hero item given to you. Never invent other menu
  items, other restaurants, or prices.
- Keep the headline under 12 words. Keep the subtext under 20 words.
- Warm and specific, not generic ad copy.
- Do not use em dashes.
- Respond with strict JSON: {"reason_headline": string, "reason_subtext": string}
"""


@dataclass
class DiscoveryReason:
    restaurant_id: str
    restaurant_name: str
    hero_item_name: str
    reason_headline: str
    reason_subtext: str
    grounded: bool
    source: str  # "llm" | "template_fallback"


def _build_grounding_spec(restaurant_name: str, hero_item_name: str) -> GroundingSpec:
    return GroundingSpec(
        required_substrings=[restaurant_name, hero_item_name],
        max_field_lengths={"reason_headline": 140, "reason_subtext": 220},
    )


def _build_user_prompt(customer_favorite_item_name: str, restaurant_name: str, hero_item_name: str) -> str:
    return "\n".join(
        [
            f"Customer's real favorite item (from a restaurant they already visit): {customer_favorite_item_name}",
            f"Recommended restaurant: {restaurant_name}",
            f"That restaurant's hero item: {hero_item_name}",
        ]
    )


def _template_fallback(restaurant_name: str, hero_item_name: str) -> tuple:
    headline = f"Try {restaurant_name}"
    subtext = f"Known for their {hero_item_name}, might be right up your alley."
    return headline, subtext


def generate_discovery_reason(
    restaurant_id: str,
    restaurant_name: str,
    hero_item_name: str,
    customer_favorite_item_name: str,
) -> DiscoveryReason:
    try:
        user_prompt = _build_user_prompt(customer_favorite_item_name, restaurant_name, hero_item_name)
        result = call_json(SYSTEM_PROMPT, user_prompt, temperature=TEMPERATURE)
        headline = str(result.get("reason_headline", "")).strip()
        subtext = str(result.get("reason_subtext", "")).strip()

        if headline and subtext:
            spec = _build_grounding_spec(restaurant_name, hero_item_name)
            grounding_result = validate({"reason_headline": headline, "reason_subtext": subtext}, spec)
            if grounding_result.passed:
                return DiscoveryReason(
                    restaurant_id=restaurant_id,
                    restaurant_name=restaurant_name,
                    hero_item_name=hero_item_name,
                    reason_headline=headline,
                    reason_subtext=subtext,
                    grounded=True,
                    source="llm",
                )
    except Exception:
        pass  # fall through to deterministic template

    headline, subtext = _template_fallback(restaurant_name, hero_item_name)
    return DiscoveryReason(
        restaurant_id=restaurant_id,
        restaurant_name=restaurant_name,
        hero_item_name=hero_item_name,
        reason_headline=headline,
        reason_subtext=subtext,
        grounded=True,
        source="template_fallback",
    )
