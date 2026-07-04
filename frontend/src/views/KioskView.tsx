import { useEffect, useMemo, useState } from "react";
import { api } from "../api/client";
import type { DemoCustomer, MenuItem, Restaurant, UpsellCard, UpsellExplain } from "../api/types";
import { CategoryIcon } from "../components/CategoryIcon";
import { HowItWorks } from "../components/HowItWorks";
import { SyntheticBadge } from "../components/SyntheticBadge";

const NEW_DINER_ID = "__new_diner__";

const RESTAURANT_EMOJI: Record<string, string> = {
  taco_truck: "🌮",
  boba_shop: "🧋",
  burger_joint: "🍔",
  poke_bowl: "🥗",
  coffee_cart: "☕",
};

export function KioskView() {
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [demoCustomers, setDemoCustomers] = useState<DemoCustomer[]>([]);
  const [restaurantId, setRestaurantId] = useState<string>("");
  const [customerId, setCustomerId] = useState<string>(NEW_DINER_ID);
  const [menu, setMenu] = useState<MenuItem[]>([]);
  const [cart, setCart] = useState<string[]>([]);
  const [upsell, setUpsell] = useState<UpsellCard | null>(null);
  const [explain, setExplain] = useState<UpsellExplain | null>(null);
  const [showExplain, setShowExplain] = useState(false);
  const [loadingUpsell, setLoadingUpsell] = useState(false);

  useEffect(() => {
    api.getRestaurants().then((rs) => {
      setRestaurants(rs);
      if (rs.length > 0) setRestaurantId(rs[0].id);
    });
    api.getDemoCustomers().then(setDemoCustomers);
  }, []);

  useEffect(() => {
    if (!restaurantId) return;
    api.getMenu(restaurantId).then(setMenu);
    setCart([]);
    setCustomerId(NEW_DINER_ID);
    setUpsell(null);
    setExplain(null);
  }, [restaurantId]);

  const effectiveCustomerId = customerId === NEW_DINER_ID ? undefined : customerId;

  useEffect(() => {
    if (!restaurantId) return;
    setLoadingUpsell(true);
    api
      .getUpsell(restaurantId, cart, effectiveCustomerId)
      .then(setUpsell)
      .catch(() => setUpsell(null))
      .finally(() => setLoadingUpsell(false));

    if (showExplain) {
      api
        .getUpsellExplain(restaurantId, cart, effectiveCustomerId)
        .then(setExplain)
        .catch(() => setExplain(null));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [restaurantId, cart, effectiveCustomerId, showExplain]);

  const cartItems = useMemo(
    () => cart.map((id) => menu.find((m) => m.id === id)).filter((m): m is MenuItem => !!m),
    [cart, menu],
  );
  const cartTotal = cartItems.reduce((sum, item) => sum + item.price, 0);

  const restaurantCustomers = demoCustomers.filter((c) => c.home_restaurant === restaurantId);
  const selectedCustomer = restaurantCustomers.find((c) => c.customer_id === customerId);

  function addToCart(itemId: string) {
    setCart((prev) => [...prev, itemId]);
  }

  function removeFromCart(index: number) {
    setCart((prev) => prev.filter((_, i) => i !== index));
  }

  function addUpsellItem() {
    if (upsell) addToCart(upsell.item_id);
  }

  const categories = Array.from(new Set(menu.map((m) => m.category)));

  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <div className="mb-6 flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-revi-navy-800">Kiosk</h1>
          <p className="text-sm text-gray-500">The diner's self-order screen.</p>
        </div>
        <SyntheticBadge />
      </div>

      <div className="mb-6 rounded-xl border border-gray-100 bg-white p-4 shadow-sm">
        <p className="mb-3 text-xs font-semibold uppercase tracking-wide text-gray-400">1. Choose a restaurant</p>
        <div className="mb-5 grid grid-cols-2 gap-2 sm:grid-cols-5">
          {restaurants.map((r) => (
            <button
              key={r.id}
              onClick={() => setRestaurantId(r.id)}
              className={`flex flex-col items-center gap-1.5 rounded-lg border px-2 py-3 text-center transition ${
                restaurantId === r.id
                  ? "border-revi-coral bg-revi-coral/5 shadow-sm"
                  : "border-gray-200 hover:border-revi-coral/40"
              }`}
            >
              <span className="text-2xl">{RESTAURANT_EMOJI[r.id] ?? "🍽️"}</span>
              <span className="text-xs font-semibold leading-tight text-revi-navy-800">{r.name}</span>
            </button>
          ))}
        </div>

        <p className="mb-3 text-xs font-semibold uppercase tracking-wide text-gray-400">2. Who's ordering?</p>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => setCustomerId(NEW_DINER_ID)}
            className={`rounded-full border px-3.5 py-1.5 text-sm font-medium transition ${
              customerId === NEW_DINER_ID
                ? "border-revi-coral bg-revi-coral text-white shadow-sm"
                : "border-gray-200 text-gray-600 hover:border-revi-coral/40"
            }`}
          >
            New / anonymous diner
          </button>
          {restaurantCustomers.map((c) => (
            <button
              key={c.customer_id}
              onClick={() => setCustomerId(c.customer_id)}
              className={`rounded-full border px-3.5 py-1.5 text-sm font-medium transition ${
                customerId === c.customer_id
                  ? "border-revi-coral bg-revi-coral text-white shadow-sm"
                  : "border-gray-200 text-gray-600 hover:border-revi-coral/40"
              }`}
            >
              {c.name} · {c.num_orders} orders
            </button>
          ))}
        </div>
        {selectedCustomer && (
          <p className="mt-2 text-xs text-gray-400">
            Regular diner, {selectedCustomer.spend_tier} spend tier. The upsell below is personalized to their history.
          </p>
        )}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          {categories.map((category) => (
            <div key={category} className="mb-6">
              <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold text-revi-navy-700">
                {category}
              </h3>
              <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                {menu
                  .filter((item) => item.category === category)
                  .map((item) => (
                    <button
                      key={item.id}
                      onClick={() => addToCart(item.id)}
                      className="flex items-center gap-3 rounded-xl border border-gray-200 bg-white px-3 py-2.5 text-left shadow-sm transition hover:border-revi-coral hover:shadow-md"
                    >
                      <CategoryIcon category={item.category} />
                      <span className="flex-1 text-sm font-medium text-revi-navy-800">{item.name}</span>
                      <span className="text-sm font-semibold text-revi-navy-600">${item.price.toFixed(2)}</span>
                    </button>
                  ))}
              </div>
            </div>
          ))}
        </div>

        <div className="lg:col-span-1">
          <div className="sticky top-4 space-y-4">
            <div className="rounded-xl border border-gray-100 bg-white p-4 shadow-sm">
              <h3 className="mb-3 text-sm font-semibold text-revi-navy-800">Cart</h3>
              {cartItems.length === 0 ? (
                <p className="text-sm text-gray-400">No items yet. Tap a menu item to add it.</p>
              ) : (
                <ul className="mb-3 space-y-1.5">
                  {cartItems.map((item, i) => (
                    <li key={i} className="flex items-center justify-between text-sm">
                      <span className="text-revi-navy-700">{item.name}</span>
                      <div className="flex items-center gap-2">
                        <span className="text-gray-500">${item.price.toFixed(2)}</span>
                        <button
                          onClick={() => removeFromCart(i)}
                          className="text-gray-300 hover:text-revi-coral"
                          aria-label="Remove"
                        >
                          &times;
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
              <div className="flex justify-between border-t border-gray-100 pt-2 text-sm font-semibold text-revi-navy-800">
                <span>Total</span>
                <span>${cartTotal.toFixed(2)}</span>
              </div>
            </div>

            {loadingUpsell && (
              <div className="rounded-xl border border-gray-100 bg-white p-4 text-sm text-gray-400 shadow-sm">
                Thinking...
              </div>
            )}

            {!loadingUpsell && upsell && (
              <div className="gradient-revi-primary rounded-xl p-4 text-white shadow-md">
                <p className="text-xs font-semibold uppercase tracking-wide text-white/80">
                  {upsell.is_cold_start ? "Suggested for you" : "Just for you"}
                </p>
                <p className="mt-1 text-lg font-bold leading-snug">{upsell.headline}</p>
                <p className="mt-1 text-sm text-white/90">{upsell.subtext}</p>
                <button
                  onClick={addUpsellItem}
                  className="mt-3 rounded-lg bg-white px-4 py-2 text-sm font-semibold text-revi-coral shadow hover:bg-white/90"
                >
                  Add ${upsell.price.toFixed(2)}
                </button>
              </div>
            )}

            <label className="flex items-center gap-2 text-sm text-gray-500">
              <input
                type="checkbox"
                checked={showExplain}
                onChange={(e) => setShowExplain(e.target.checked)}
                className="rounded accent-revi-coral"
              />
              Explain this suggestion
            </label>

            {showExplain && explain && (
              <div className="rounded-xl border border-gray-100 bg-white p-4 text-sm shadow-sm">
                <p className="mb-2 font-semibold text-revi-navy-800">EV ranking</p>
                <p className="mb-3 text-xs text-gray-500">{explain.weights.formula}</p>
                <div className="space-y-2">
                  {explain.ranked_candidates.slice(0, 5).map((c, i) => (
                    <div key={c.item_id} className="rounded-lg bg-gray-50 p-2">
                      <div className="flex justify-between font-medium text-revi-navy-700">
                        <span>
                          {i + 1}. {c.item_name}
                        </span>
                        <span>EV ${c.ev.toFixed(2)}</span>
                      </div>
                      <div className="mt-1 text-xs text-gray-500">
                        P(accept)={c.p_accept.toFixed(2)} · co-occ={c.co_occurrence_component.toFixed(2)} ·
                        affinity={c.personal_affinity_component.toFixed(2)} · category=
                        {c.category_fit_component.toFixed(2)} · {c.source}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <HowItWorks
              title="Kiosk upsell pipeline"
              steps={[
                "Find items that historically co-occur with what's already in the cart, broadened with semantic embeddings when history is thin.",
                "Rank candidates by expected value: P(accept) x price, where P(accept) blends co-occurrence strength, personal favorites, and category fit.",
                "An LLM (Groq / Llama 3.3) phrases the top pick into a natural kiosk line, strictly grounded in the item and price chosen above.",
                "A grounding guard checks the LLM output against the real data and rejects/replaces anything that doesn't match.",
              ]}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
