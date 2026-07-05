"""LLM phrasing for the kiosk upsell card, with a grounding guard.

The LLM's only job is to phrase a natural kiosk line for an item we've
already chosen algorithmically (see upsell.py). It must never invent items,
prices, or claims not present in the data we hand it. The grounding guard
is real validation code, not a comment: any output that fails validation is
rejected and replaced with a deterministic template fallback so the demo
never shows a broken card.
"""

from dataclasses import dataclass
from typing import Optional

from app.core.llm_client import call_json
from app.core.reliability.grounding import GroundingSpec, NumericCheck, validate

TEMPERATURE = 0.2

SYSTEM_PROMPT = """You are writing a short upsell prompt for a restaurant self-order kiosk.
You will be given the item to suggest, its price, what's already in the cart, and light
customer context. Write a natural, appetizing one-line headline and a short subtext.

Rules:
- Only mention the exact item name and price given to you. Never invent other items or prices.
- Do not mention any item that is not explicitly provided to you.
- Keep the headline under 12 words. Keep the subtext under 16 words.
- Sound like a friendly kiosk prompt, not an ad. No exclamation-point spam.
- Do not use em dashes.
- Respond with strict JSON: {"headline": string, "subtext": string}
"""


@dataclass
class UpsellCard:
    item_id: str
    item_name: str
    price: float
    headline: str
    subtext: str
    grounded: bool
    source: str  # "llm" | "template_fallback"


def _build_user_prompt(item: dict, price: float, cart_items: list, profile: Optional[dict]) -> str:
    cart_names = [c["name"] for c in cart_items]
    lines = [
        f"Suggested item: {item['name']}",
        f"Price: ${price:.2f}",
        f"Category: {item['category']}",
        f"Current cart: {', '.join(cart_names) if cart_names else '(empty)'}",
    ]
    if profile:
        if profile.get("favorite_item_ids") and item["id"] in profile["favorite_item_ids"]:
            lines.append("Note: this is one of this customer's favorite items.")
        if profile.get("favorite_category") == item["category"]:
            lines.append(f"Note: this customer often orders from the {item['category']} category.")
    else:
        lines.append("Note: this is a new/anonymous diner, no order history.")
    return "\n".join(lines)


def _template_fallback(item: dict, price: float, cart_items: list) -> tuple:
    if cart_items:
        headline = f"Add {item['name']} to your order?"
        subtext = f"Goes great with {cart_items[0]['name']}, ${price:.2f}"
    else:
        headline = f"Try our {item['name']}"
        subtext = f"A popular pick, ${price:.2f}"
    return headline, subtext


def _build_grounding_spec(item: dict, price: float) -> GroundingSpec:
    return GroundingSpec(
        required_substrings=[item["name"]],
        numeric_checks=[NumericCheck(pattern=r"\$(\d+(?:\.\d{1,2})?)", allowed_values={f"{price:.2f}"})],
        max_field_lengths={"headline": 140, "subtext": 200},
    )


def generate_upsell_card(
    item: dict,
    price: float,
    cart_items: list,
    profile: Optional[dict] = None,
) -> UpsellCard:
    try:
        user_prompt = _build_user_prompt(item, price, cart_items, profile)
        result = call_json(SYSTEM_PROMPT, user_prompt, temperature=TEMPERATURE)
        headline = str(result.get("headline", "")).strip()
        subtext = str(result.get("subtext", "")).strip()

        if headline and subtext:
            grounding_result = validate({"headline": headline, "subtext": subtext}, _build_grounding_spec(item, price))
            if grounding_result.passed:
                return UpsellCard(
                    item_id=item["id"],
                    item_name=item["name"],
                    price=price,
                    headline=headline,
                    subtext=subtext,
                    grounded=True,
                    source="llm",
                )
    except Exception:
        pass  # fall through to deterministic template

    headline, subtext = _template_fallback(item, price, cart_items)
    return UpsellCard(
        item_id=item["id"],
        item_name=item["name"],
        price=price,
        headline=headline,
        subtext=subtext,
        grounded=True,
        source="template_fallback",
    )
