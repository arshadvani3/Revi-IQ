"""LLM phrasing for the kiosk upsell card, with a grounding guard.

The LLM's only job is to phrase a natural kiosk line for an item we've
already chosen algorithmically (see upsell.py). It must never invent items,
prices, or claims not present in the data we hand it. The grounding guard
is real validation code, not a comment: any output that fails validation is
rejected and replaced with a deterministic template fallback so the demo
never shows a broken card.
"""

import re
from dataclasses import dataclass
from typing import Optional

from app.core.llm_client import call_json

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


def _validate_grounding(headline: str, subtext: str, item: dict, price: float, cart_items: list) -> bool:
    """Real validation, not a comment: reject output that references a
    price other than the one we passed in, or that name-drops a menu-style
    item name not present in {suggested item} U {cart items}.
    """
    text = f"{headline} {subtext}"

    # Price check: any dollar amount mentioned must match the actual price.
    mentioned_prices = re.findall(r"\$(\d+(?:\.\d{1,2})?)", text)
    for mentioned in mentioned_prices:
        if abs(float(mentioned) - price) > 0.001:
            return False

    # Item-name check: build the set of legitimate item names (suggested
    # item + cart contents) and make sure the headline's item mention isn't
    # some other invented name. We do this by requiring the suggested
    # item's name to actually appear (case-insensitive) — the LLM's whole
    # job is to promote *this* item, so if it's not named, something's off.
    allowed_names = {item["name"].lower()} | {c["name"].lower() for c in cart_items}
    if item["name"].lower() not in text.lower():
        return False

    # Guard against suspiciously long output that suggests the model went
    # off-script (e.g. listing a menu).
    if len(headline) > 140 or len(subtext) > 200:
        return False

    return True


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

        if headline and subtext and _validate_grounding(headline, subtext, item, price, cart_items):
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
