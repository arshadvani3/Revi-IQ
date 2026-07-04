"""Lever 1 endpoints: kiosk upsell card + explain panel."""

from fastapi import APIRouter, HTTPException

from app.core.upsell import get_upsell_ranking
from app.core.upsell_phrasing import generate_upsell_card
from app.schemas import ExplainCandidate, UpsellCardResponse, UpsellExplainResponse, UpsellRequest
from app.state import get_state

router = APIRouter()


def _resolve_ranking(req: UpsellRequest):
    state = get_state()

    if req.restaurant_id not in state.menus:
        raise HTTPException(status_code=404, detail=f"Unknown restaurant_id: {req.restaurant_id}")

    menu_items = state.menu_for_restaurant(req.restaurant_id)
    menu_item_ids = {item["id"] for item in menu_items}
    for item_id in req.cart_item_ids:
        if item_id not in menu_item_ids:
            raise HTTPException(status_code=400, detail=f"Item {item_id} not on menu for {req.restaurant_id}")

    profile = None
    if req.customer_id:
        profile = state.profiles.get(req.customer_id)
        if profile is None:
            raise HTTPException(status_code=404, detail=f"Unknown customer_id: {req.customer_id}")

    is_cold_start = profile is None

    ranked = get_upsell_ranking(
        cart_item_ids=req.cart_item_ids,
        restaurant_id=req.restaurant_id,
        menu_items=menu_items,
        co_occurrence=state.co_occurrence,
        embeddings=state.embeddings,
        item_popularity=state.item_popularity,
        profile=profile,
    )
    return state, ranked, is_cold_start


@router.post("/upsell", response_model=UpsellCardResponse)
def post_upsell(req: UpsellRequest):
    state, ranked, is_cold_start = _resolve_ranking(req)

    if not ranked:
        raise HTTPException(status_code=404, detail="No upsell candidates available for this restaurant")

    top = ranked[0]
    item = state.menu_item(top.item_id)
    cart_items = [state.menu_item(iid) for iid in req.cart_item_ids]
    cart_items = [c for c in cart_items if c is not None]

    profile = state.profiles.get(req.customer_id) if req.customer_id else None
    card = generate_upsell_card(item, top.price, cart_items, profile)

    return UpsellCardResponse(
        item_id=card.item_id,
        item_name=card.item_name,
        price=card.price,
        headline=card.headline,
        subtext=card.subtext,
        grounded=card.grounded,
        source=card.source,
        is_cold_start=is_cold_start,
    )


@router.post("/upsell/explain", response_model=UpsellExplainResponse)
def post_upsell_explain(req: UpsellRequest):
    state, ranked, is_cold_start = _resolve_ranking(req)

    candidates = []
    for c in ranked:
        item = state.menu_item(c.item_id)
        candidates.append(
            ExplainCandidate(
                item_id=c.item_id,
                item_name=item["name"] if item else c.item_id,
                price=c.price,
                p_accept=c.p_accept,
                ev=c.ev,
                co_occurrence_component=c.co_occurrence_component,
                personal_affinity_component=c.personal_affinity_component,
                category_fit_component=c.category_fit_component,
                source=c.source,
            )
        )

    return UpsellExplainResponse(
        cart_item_ids=req.cart_item_ids,
        customer_id=req.customer_id,
        is_cold_start=is_cold_start,
        weights={
            "co_occurrence": 0.5,
            "personal_affinity": 0.3,
            "category_fit": 0.2,
            "formula": "EV = P(accept) * price; P(accept) = 0.5*co_occurrence + 0.3*personal_affinity + 0.2*category_fit, clamped to [0.05, 0.95]",
        },
        ranked_candidates=candidates,
    )
