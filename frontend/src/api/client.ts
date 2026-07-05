import type {
  Campaign,
  ChurnListItem,
  ChurnSearchResponse,
  DemoCustomer,
  DiscoveryExplain,
  DiscoveryResult,
  MenuItem,
  Restaurant,
  UpsellCard,
  UpsellExplain,
} from "./types";

const BASE_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed: ${res.status}`);
  }
  return res.json();
}

export const api = {
  getRestaurants: () => request<Restaurant[]>("/restaurants"),
  getMenu: (restaurantId: string) => request<MenuItem[]>(`/restaurants/${restaurantId}/menu`),
  getDemoCustomers: () => request<DemoCustomer[]>("/customers/demo"),

  getUpsell: (restaurantId: string, cartItemIds: string[], customerId?: string) =>
    request<UpsellCard>("/upsell", {
      method: "POST",
      body: JSON.stringify({
        restaurant_id: restaurantId,
        cart_item_ids: cartItemIds,
        customer_id: customerId ?? null,
      }),
    }),

  getUpsellExplain: (restaurantId: string, cartItemIds: string[], customerId?: string) =>
    request<UpsellExplain>("/upsell/explain", {
      method: "POST",
      body: JSON.stringify({
        restaurant_id: restaurantId,
        cart_item_ids: cartItemIds,
        customer_id: customerId ?? null,
      }),
    }),

  getChurnList: () => request<ChurnListItem[]>("/churn/list"),

  searchChurn: (query: string) =>
    request<ChurnSearchResponse>("/churn/search", {
      method: "POST",
      body: JSON.stringify({ query }),
    }),

  generateCampaign: (customerId: string) =>
    request<Campaign>("/campaign", {
      method: "POST",
      body: JSON.stringify({ customer_id: customerId }),
    }),

  getDiscovery: (customerId: string) => request<DiscoveryResult>(`/discovery/${customerId}`),

  getDiscoveryExplain: (customerId: string) => request<DiscoveryExplain>(`/discovery/${customerId}/explain`),
};
