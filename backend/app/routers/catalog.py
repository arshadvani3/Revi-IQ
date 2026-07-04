"""Read-only catalog endpoints the frontend needs to build the kiosk UI:
restaurants, menus, and a demo customer picker list.
"""

from fastapi import APIRouter, HTTPException

from app.state import get_state

router = APIRouter()


@router.get("/restaurants")
def get_restaurants():
    state = get_state()
    return state.restaurants


@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(restaurant_id: str):
    state = get_state()
    if restaurant_id not in state.menus:
        raise HTTPException(status_code=404, detail=f"Unknown restaurant_id: {restaurant_id}")
    return state.menus[restaurant_id]


@router.get("/customers/demo")
def get_demo_customers():
    """A curated slice of customers for the kiosk demo picker: a few
    regulars across different restaurants plus general stats, so the UI
    doesn't have to sift through all 400.
    """
    state = get_state()
    regulars = [
        p for p in state.profiles.values()
        if p["num_orders"] >= 10 and not p["churn_risk"]
    ]
    regulars.sort(key=lambda p: p["num_orders"], reverse=True)

    seen_restaurants = set()
    picks = []
    for p in regulars:
        if p["home_restaurant"] in seen_restaurants:
            continue
        seen_restaurants.add(p["home_restaurant"])
        picks.append(p)
        if len(picks) >= 5:
            break

    return [
        {
            "customer_id": p["customer_id"],
            "name": p["name"],
            "home_restaurant": p["home_restaurant"],
            "num_orders": p["num_orders"],
            "spend_tier": p["spend_tier"],
        }
        for p in picks
    ]


@router.get("/customers/{customer_id}/profile")
def get_customer_profile(customer_id: str):
    state = get_state()
    profile = state.profiles.get(customer_id)
    if profile is None:
        raise HTTPException(status_code=404, detail=f"Unknown customer_id: {customer_id}")
    return profile
