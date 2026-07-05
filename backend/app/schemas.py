"""Pydantic request/response models for the API."""

from typing import Optional

from pydantic import BaseModel


class UpsellRequest(BaseModel):
    restaurant_id: str
    cart_item_ids: list[str] = []
    customer_id: Optional[str] = None


class UpsellCardResponse(BaseModel):
    item_id: str
    item_name: str
    price: float
    headline: str
    subtext: str
    grounded: bool
    source: str
    is_cold_start: bool


class ExplainCandidate(BaseModel):
    item_id: str
    item_name: str
    price: float
    p_accept: float
    ev: float
    co_occurrence_component: float
    personal_affinity_component: float
    category_fit_component: float
    source: str


class UpsellExplainResponse(BaseModel):
    cart_item_ids: list[str]
    customer_id: Optional[str]
    is_cold_start: bool
    weights: dict
    ranked_candidates: list[ExplainCandidate]


class ChurnListItem(BaseModel):
    customer_id: str
    name: str
    home_restaurant: str
    value_at_risk: float
    recency_days: int
    num_orders: int
    avg_spend: float
    spend_tier: str
    favorite_item_names: list[str]
    matched_item_name: Optional[str] = None
    matched_category: Optional[str] = None


class ChurnSearchRequest(BaseModel):
    query: str


class ChurnSearchResponse(BaseModel):
    query: str
    filter_applied: dict
    results: list[ChurnListItem]


class CampaignRequest(BaseModel):
    customer_id: str


class CampaignResponse(BaseModel):
    customer_id: str
    subject: str
    body: str
    suggested_offer: str
    offer_tier: str
    channel: str
    grounded: bool
    source: str


class DiscoveryCandidateResponse(BaseModel):
    restaurant_id: str
    restaurant_name: str
    similarity_score: float
    collaborative_score: float
    discovery_score: float
    source: str


class DiscoveryResponse(BaseModel):
    customer_id: str
    restaurant_id: str
    restaurant_name: str
    hero_item_name: str
    reason_headline: str
    reason_subtext: str
    grounded: bool
    source: str
    is_cold_start: bool


class DiscoveryExplainResponse(BaseModel):
    customer_id: str
    is_cold_start: bool
    weights: dict
    ranked_candidates: list[DiscoveryCandidateResponse]
