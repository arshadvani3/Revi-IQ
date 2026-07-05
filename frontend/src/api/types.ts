export interface Restaurant {
  id: string;
  name: string;
  type: string;
}

export interface MenuItem {
  id: string;
  name: string;
  category: string;
  price: number;
}

export interface DemoCustomer {
  customer_id: string;
  name: string;
  home_restaurant: string;
  num_orders: number;
  spend_tier: string;
}

export interface CustomerProfile {
  customer_id: string;
  name: string;
  num_orders: number;
  total_spend: number;
  avg_spend: number;
  spend_tier: string;
  orders_per_month: number;
  recency_days: number;
  avg_gap_days: number;
  churn_risk: boolean;
  value_at_risk: number;
  favorite_item_ids: string[];
  favorite_category: string | null;
  home_restaurant: string;
  preferred_time_of_day: string | null;
  first_order_at: string;
  last_order_at: string;
}

export interface UpsellCard {
  item_id: string;
  item_name: string;
  price: number;
  headline: string;
  subtext: string;
  grounded: boolean;
  source: string;
  is_cold_start: boolean;
}

export interface ExplainCandidate {
  item_id: string;
  item_name: string;
  price: number;
  p_accept: number;
  ev: number;
  co_occurrence_component: number;
  personal_affinity_component: number;
  category_fit_component: number;
  source: string;
}

export interface UpsellExplain {
  cart_item_ids: string[];
  customer_id: string | null;
  is_cold_start: boolean;
  weights: {
    co_occurrence: number;
    personal_affinity: number;
    category_fit: number;
    formula: string;
  };
  ranked_candidates: ExplainCandidate[];
}

export interface ChurnListItem {
  customer_id: string;
  name: string;
  home_restaurant: string;
  value_at_risk: number;
  recency_days: number;
  num_orders: number;
  avg_spend: number;
  spend_tier: string;
  favorite_item_names: string[];
  matched_item_name: string | null;
  matched_category: string | null;
}

export interface ChurnSearchResponse {
  query: string;
  filter_applied: Record<string, string | number | null>;
  results: ChurnListItem[];
}

export interface Campaign {
  customer_id: string;
  subject: string;
  body: string;
  suggested_offer: string;
  offer_tier: string;
  channel: string;
  grounded: boolean;
  source: string;
}

export interface DiscoveryResult {
  customer_id: string;
  restaurant_id: string;
  restaurant_name: string;
  hero_item_name: string;
  reason_headline: string;
  reason_subtext: string;
  grounded: boolean;
  source: string;
  is_cold_start: boolean;
}

export interface DiscoveryCandidate {
  restaurant_id: string;
  restaurant_name: string;
  similarity_score: number;
  collaborative_score: number;
  discovery_score: number;
  source: string;
}

export interface DiscoveryExplain {
  customer_id: string;
  is_cold_start: boolean;
  weights: {
    taste_similarity: number;
    collaborative: number;
    formula: string;
  };
  ranked_candidates: DiscoveryCandidate[];
}
