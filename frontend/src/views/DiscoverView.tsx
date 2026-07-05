import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { DemoCustomer, DiscoveryExplain, DiscoveryResult } from "../api/types";
import { HowItWorks } from "../components/HowItWorks";
import { SyntheticBadge } from "../components/SyntheticBadge";

const RESTAURANT_EMOJI: Record<string, string> = {
  taco_truck: "🌮",
  boba_shop: "🧋",
  burger_joint: "🍔",
  poke_bowl: "🥗",
  coffee_cart: "☕",
};

export function DiscoverView() {
  const [demoCustomers, setDemoCustomers] = useState<DemoCustomer[]>([]);
  const [customerId, setCustomerId] = useState<string>("");
  const [result, setResult] = useState<DiscoveryResult | null>(null);
  const [explain, setExplain] = useState<DiscoveryExplain | null>(null);
  const [showExplain, setShowExplain] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getDemoCustomers().then((customers) => {
      setDemoCustomers(customers);
      if (customers.length > 0) setCustomerId(customers[0].customer_id);
    });
  }, []);

  useEffect(() => {
    if (!customerId) return;
    setLoading(true);
    setError(null);
    api
      .getDiscovery(customerId)
      .then(setResult)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));

    if (showExplain) {
      api.getDiscoveryExplain(customerId).then(setExplain).catch(() => setExplain(null));
    }
  }, [customerId, showExplain]);

  const selectedCustomer = demoCustomers.find((c) => c.customer_id === customerId);

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <div className="mb-6 flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-revi-navy-800">Discover</h1>
          <p className="text-sm text-gray-500">
            Restaurants in the network this diner hasn't tried yet, but would likely love.
          </p>
        </div>
        <SyntheticBadge />
      </div>

      <div className="mb-6 rounded-xl border border-gray-100 bg-white p-4 shadow-sm">
        <p className="mb-3 text-xs font-semibold uppercase tracking-wide text-gray-400">Pick a diner</p>
        <div className="flex flex-wrap gap-2">
          {demoCustomers.map((c) => (
            <button
              key={c.customer_id}
              onClick={() => setCustomerId(c.customer_id)}
              className={`flex items-center gap-1.5 rounded-full border px-3.5 py-1.5 text-sm font-medium transition ${
                customerId === c.customer_id
                  ? "border-revi-coral bg-revi-coral text-white shadow-sm"
                  : "border-gray-200 text-gray-600 hover:border-revi-coral/40"
              }`}
            >
              <span>{RESTAURANT_EMOJI[c.home_restaurant] ?? "🍽️"}</span>
              {c.name}
            </button>
          ))}
        </div>
        {selectedCustomer && (
          <p className="mt-2 text-xs text-gray-400">
            Regular at {selectedCustomer.home_restaurant.replace("_", " ")}, {selectedCustomer.num_orders} orders,{" "}
            {selectedCustomer.spend_tier} spend tier.
          </p>
        )}
      </div>

      <div className="mb-6">
        <HowItWorks
          title="Discovery pipeline"
          steps={[
            "Build a taste vector for the customer by averaging the embeddings of every item they've ordered, weighted by how often they order it.",
            "Build a taste vector for every restaurant by averaging its menu's item embeddings, weighted by overall popularity.",
            "Score each restaurant the customer hasn't visited: 0.7x taste similarity (cosine distance between the two vectors) plus 0.3x a collaborative signal, the fraction of their nearest taste-neighbor customers who have actually visited that restaurant.",
            "An LLM (Groq / Llama 3.3) writes a short, grounded reason for the top pick, referencing only the customer's real favorite item and the restaurant's real hero item.",
            "New or thin-history diners fall back to network-popular restaurants, lightly biased toward their one known preference. Nothing crashes on an empty taste vector.",
          ]}
        />
      </div>

      {loading && (
        <div className="rounded-xl border border-gray-100 bg-white p-6 text-center text-sm text-gray-400 shadow-sm">
          Finding restaurants you'd love...
        </div>
      )}

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-600">{error}</div>
      )}

      {!loading && result && (
        <div className="space-y-4">
          <div className="overflow-hidden rounded-xl border border-gray-100 bg-white shadow-md">
            <div className="gradient-revi-primary flex items-center justify-between px-5 py-2.5">
              <span className="text-xs font-semibold uppercase tracking-wide text-white">
                {result.is_cold_start ? "Popular in the network" : "Restaurant you'd love"}
              </span>
              <span className="text-xl">{RESTAURANT_EMOJI[result.restaurant_id] ?? "🍽️"}</span>
            </div>
            <div className="p-5">
              <p className="text-lg font-bold leading-snug text-revi-navy-800">{result.reason_headline}</p>
              <p className="mt-2 text-sm text-gray-600">{result.reason_subtext}</p>
              <p className="mt-3 text-sm font-semibold text-revi-coral">
                Hero item: {result.hero_item_name}
              </p>
            </div>
          </div>

          <label className="flex items-center gap-2 text-sm text-gray-500">
            <input
              type="checkbox"
              checked={showExplain}
              onChange={(e) => setShowExplain(e.target.checked)}
              className="rounded accent-revi-coral"
            />
            Explain this recommendation
          </label>

          {showExplain && explain && (
            <div className="rounded-xl border border-gray-100 bg-white p-4 text-sm shadow-sm">
              <p className="mb-2 font-semibold text-revi-navy-800">Taste-match ranking</p>
              <p className="mb-3 text-xs text-gray-500">{explain.weights.formula}</p>
              <div className="space-y-2">
                {explain.ranked_candidates.map((c, i) => (
                  <div key={c.restaurant_id} className="flex items-center gap-3 rounded-lg bg-gray-50 p-2">
                    <span className="text-lg">{RESTAURANT_EMOJI[c.restaurant_id] ?? "🍽️"}</span>
                    <div className="flex-1">
                      <div className="flex justify-between font-medium text-revi-navy-700">
                        <span>
                          {i + 1}. {c.restaurant_name}
                        </span>
                        <span>score {c.discovery_score.toFixed(3)}</span>
                      </div>
                      <div className="mt-0.5 text-xs text-gray-500">
                        similarity={c.similarity_score.toFixed(3)} · collaborative={c.collaborative_score.toFixed(3)} ·{" "}
                        {c.source}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
