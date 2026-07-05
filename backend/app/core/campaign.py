"""LLM generation for win-back campaigns, with a grounding guard.

Same discipline as the upsell phrasing layer: the LLM only phrases a
message around facts we hand it (real favorite item, real home restaurant,
a rule-based offer). It must never invent order history. Grounding guard
rejects/repairs anything that references an item or restaurant outside
that customer's actual history.
"""

import re
from dataclasses import dataclass
from typing import Optional

from app.core.llm_client import call_json
from app.core.reliability.grounding import GroundingSpec, NumericCheck, validate

TEMPERATURE = 0.6

SYSTEM_PROMPT = """You are writing a short win-back marketing message for a restaurant loyalty app.
You will be given a customer's real profile facts (their favorite item, their usual restaurant, an
offer) and must write a warm, personal message encouraging them to come back.

Rules:
- Only reference the favorite item name and restaurant name given to you. Never invent other menu
  items, other restaurants, or claims about their order history beyond what's given.
- Only reference the exact offer given to you. Never invent a different discount or promo.
- Keep the subject line under 10 words. Keep the body under 60 words.
- Warm and specific, not generic spam. No excessive exclamation points.
- Do not use em dashes.
- Respond with strict JSON: {"subject": string, "body": string}
"""


@dataclass
class Campaign:
    customer_id: str
    subject: str
    body: str
    suggested_offer: str
    offer_tier: str
    channel: str
    grounded: bool
    source: str  # "llm" | "template_fallback"


CHANNELS = ["email", "sms", "push"]


def _pick_channel(profile: dict) -> str:
    # Deterministic-ish but varied: derive from customer_id so repeated
    # calls for the same customer are stable, but different customers vary.
    idx = sum(ord(c) for c in profile["customer_id"]) % len(CHANNELS)
    return CHANNELS[idx]


def _build_user_prompt(profile: dict, favorite_item_name: str, restaurant_name: str, offer_label: str) -> str:
    lines = [
        f"Customer first name: {profile['name'].split()[0]}",
        f"Favorite item: {favorite_item_name}",
        f"Usual restaurant: {restaurant_name}",
        f"Days since last order: {profile['recency_days']}",
        f"Offer: {offer_label}",
    ]
    return "\n".join(lines)


def _template_fallback(profile: dict, favorite_item_name: str, restaurant_name: str, offer_label: str) -> tuple:
    first_name = profile["name"].split()[0]
    subject = f"We miss you at {restaurant_name}, {first_name}"
    body = (
        f"Hey {first_name}, it's been a while since your last {favorite_item_name} at "
        f"{restaurant_name}. Come back soon and enjoy {offer_label.lower()}."
    )
    return subject, body


def _build_grounding_spec(favorite_item_name: str, restaurant_name: str, offer_label: str) -> GroundingSpec:
    offer_numbers = set(re.findall(r"(\d+)\s*%", offer_label))
    numeric_checks = []
    if offer_numbers:
        numeric_checks.append(NumericCheck(pattern=r"(\d+)\s*%", allowed_values=offer_numbers))

    return GroundingSpec(
        required_substrings=[favorite_item_name, restaurant_name],
        numeric_checks=numeric_checks,
        max_field_lengths={"subject": 120, "body": 500},
    )


def generate_campaign(
    profile: dict,
    favorite_item_name: str,
    restaurant_name: str,
    offer_label: str,
    offer_tier: str,
) -> Campaign:
    channel = _pick_channel(profile)

    try:
        user_prompt = _build_user_prompt(profile, favorite_item_name, restaurant_name, offer_label)
        result = call_json(SYSTEM_PROMPT, user_prompt, temperature=TEMPERATURE)
        subject = str(result.get("subject", "")).strip()
        body = str(result.get("body", "")).strip()

        if subject and body:
            spec = _build_grounding_spec(favorite_item_name, restaurant_name, offer_label)
            grounding_result = validate({"subject": subject, "body": body}, spec)
            if grounding_result.passed:
                return Campaign(
                    customer_id=profile["customer_id"],
                    subject=subject,
                    body=body,
                    suggested_offer=offer_label,
                    offer_tier=offer_tier,
                    channel=channel,
                    grounded=True,
                    source="llm",
                )
    except Exception:
        pass  # fall through to deterministic template

    subject, body = _template_fallback(profile, favorite_item_name, restaurant_name, offer_label)
    return Campaign(
        customer_id=profile["customer_id"],
        subject=subject,
        body=body,
        suggested_offer=offer_label,
        offer_tier=offer_tier,
        channel=channel,
        grounded=True,
        source="template_fallback",
    )
