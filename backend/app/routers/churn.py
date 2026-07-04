"""Lever 2 endpoints: faded customer list + win-back campaign generation."""

from fastapi import APIRouter, HTTPException

from app.core.campaign import generate_campaign
from app.core.churn import get_faded_customers, pick_offer
from app.core.churn_search import apply_filter, parse_query
from app.schemas import (
    CampaignRequest,
    CampaignResponse,
    ChurnListItem,
    ChurnSearchRequest,
    ChurnSearchResponse,
)
from app.state import get_state

router = APIRouter()


def _build_churn_list(state) -> list[dict]:
    faded = get_faded_customers(state.profiles)

    items = []
    for profile in faded:
        favorite_names = []
        favorite_categories = []
        for item_id in profile.get("favorite_item_ids", []):
            item = state.menu_item(item_id)
            if item:
                favorite_names.append(item["name"])
                favorite_categories.append(item["category"])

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
                "matched_item_name": favorite_names[0] if favorite_names else None,
                "matched_category": favorite_categories[0] if favorite_categories else None,
            }
        )
    return items


@router.get("/churn/list", response_model=list[ChurnListItem])
def get_churn_list():
    state = get_state()
    return _build_churn_list(state)


@router.post("/churn/search", response_model=ChurnSearchResponse)
def post_churn_search(req: ChurnSearchRequest):
    state = get_state()
    churn_items = _build_churn_list(state)

    categories = sorted({item["category"] for items in state.menus.values() for item in items})
    restaurant_ids = [r["id"] for r in state.restaurants]
    item_to_category = {
        item["name"]: item["category"] for items in state.menus.values() for item in items
    }

    filt = parse_query(req.query, categories, restaurant_ids)
    results = apply_filter(churn_items, item_to_category, filt)

    return ChurnSearchResponse(
        query=req.query,
        filter_applied={
            "favorite_category": filt.favorite_category,
            "home_restaurant": filt.home_restaurant,
            "spend_tier": filt.spend_tier,
            "min_recency_days": filt.min_recency_days,
            "max_recency_days": filt.max_recency_days,
            "min_value_at_risk": filt.min_value_at_risk,
            "sort_by": filt.sort_by,
        },
        results=[ChurnListItem(**item) for item in results],
    )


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
