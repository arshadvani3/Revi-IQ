"""Lever 2 endpoints: faded customer list + win-back campaign generation."""

from fastapi import APIRouter, HTTPException

from app.core.campaign import generate_campaign
from app.core.churn import get_faded_customers, pick_offer
from app.schemas import CampaignRequest, CampaignResponse, ChurnListItem
from app.state import get_state

router = APIRouter()


def _build_churn_list(state) -> list[dict]:
    faded = get_faded_customers(state.profiles)

    items = []
    for profile in faded:
        favorite_names = []
        for item_id in profile.get("favorite_item_ids", []):
            item = state.menu_item(item_id)
            if item:
                favorite_names.append(item["name"])

        items.append(
            {
                "customer_id": profile["customer_id"],
                "name": profile["name"],
                "home_restaurant": profile["home_restaurant"],
                "value_at_risk": profile["value_at_risk"],
                "recency_days": profile["recency_days"],
                "num_orders": profile["num_orders"],
                "avg_spend": profile["avg_spend"],
                "spend_tier": profile["spend_tier"],
                "favorite_item_names": favorite_names,
            }
        )
    return items


@router.get("/churn/list", response_model=list[ChurnListItem])
def get_churn_list():
    state = get_state()
    return _build_churn_list(state)


@router.post("/campaign", response_model=CampaignResponse)
def post_campaign(req: CampaignRequest):
    state = get_state()
    profile = state.profiles.get(req.customer_id)
    if profile is None:
        raise HTTPException(status_code=404, detail=f"Unknown customer_id: {req.customer_id}")
    if not profile["churn_risk"]:
        raise HTTPException(status_code=400, detail="Customer is not flagged as churn_risk")

    favorite_item_ids = profile.get("favorite_item_ids", [])
    if not favorite_item_ids:
        raise HTTPException(status_code=422, detail="Customer has no favorite items to ground a campaign in")

    favorite_item = state.menu_item(favorite_item_ids[0])
    restaurant = next((r for r in state.restaurants if r["id"] == profile["home_restaurant"]), None)
    if favorite_item is None or restaurant is None:
        raise HTTPException(status_code=500, detail="Could not resolve grounding data for this customer")

    offer = pick_offer(profile["value_at_risk"])

    campaign = generate_campaign(
        profile=profile,
        favorite_item_name=favorite_item["name"],
        restaurant_name=restaurant["name"],
        offer_label=offer.label,
        offer_tier=offer.tier,
    )

    return CampaignResponse(
        customer_id=campaign.customer_id,
        subject=campaign.subject,
        body=campaign.body,
        suggested_offer=campaign.suggested_offer,
        offer_tier=campaign.offer_tier,
        channel=campaign.channel,
        grounded=campaign.grounded,
        source=campaign.source,
    )
