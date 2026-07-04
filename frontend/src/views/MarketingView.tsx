import { useEffect, useMemo, useState } from "react";
import { api } from "../api/client";
import type { Campaign, ChurnListItem, ChurnSearchResponse } from "../api/types";
import { HowItWorks } from "../components/HowItWorks";
import { SyntheticBadge } from "../components/SyntheticBadge";

const TIER_STYLES: Record<string, string> = {
  high: "bg-revi-coral/10 text-revi-coral",
  mid: "bg-revi-gold/20 text-amber-700",
  low: "bg-gray-100 text-gray-600",
  minimal: "bg-gray-100 text-gray-400",
};

const CHANNEL_ICON: Record<string, string> = {
  email: "✉️",
  sms: "💬",
  push: "🔔",
};

export function MarketingView() {
  const [customers, setCustomers] = useState<ChurnListItem[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [campaign, setCampaign] = useState<Campaign | null>(null);
  const [loadingCampaign, setLoadingCampaign] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [searchInput, setSearchInput] = useState("");
  const [searchResult, setSearchResult] = useState<ChurnSearchResponse | null>(null);
  const [searching, setSearching] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);

  useEffect(() => {
    api.getChurnList().then(setCustomers);
  }, []);

  function runSearch(e: React.FormEvent) {
    e.preventDefault();
    if (!searchInput.trim()) {
      setSearchResult(null);
      return;
    }
    setSearching(true);
    setSearchError(null);
    api
      .searchChurn(searchInput.trim())
      .then(setSearchResult)
      .catch((e) => setSearchError(e.message))
      .finally(() => setSearching(false));
  }

  function clearSearch() {
    setSearchInput("");
    setSearchResult(null);
    setSearchError(null);
  }

  const displayedCustomers = searchResult ? searchResult.results : customers;
  const activeFilters = searchResult
    ? Object.entries(searchResult.filter_applied).filter(([, v]) => v !== null && v !== "value_at_risk")
    : [];

  function selectCustomer(customerId: string) {
    setSelectedId(customerId);
    setCampaign(null);
    setError(null);
    generateCampaign(customerId);
  }

  function generateCampaign(customerId: string) {
    setLoadingCampaign(true);
    setError(null);
    api
      .generateCampaign(customerId)
      .then(setCampaign)
      .catch((e) => setError(e.message))
      .finally(() => setLoadingCampaign(false));
  }

  const selected = customers.find((c) => c.customer_id === selectedId) ?? null;

  const stats = useMemo(() => {
    const totalAtRisk = customers.reduce((sum, c) => sum + c.value_at_risk, 0);
    const highValue = customers.filter((c) => c.value_at_risk >= 150).length;
    return { count: customers.length, totalAtRisk, highValue };
  }, [customers]);

  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <div className="mb-6 flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-revi-navy-800">Marketing Dashboard</h1>
          <p className="text-sm text-gray-500">
            Faded customers ranked by value-at-risk, ready for a win-back campaign.
          </p>
        </div>
        <SyntheticBadge />
      </div>

      <div className="mb-6 grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div className="flex items-center gap-3 rounded-xl border border-gray-100 bg-white p-4 shadow-sm">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-revi-coral/10 text-lg">
            👋
          </div>
          <div>
            <p className="text-xs text-gray-400">Faded customers</p>
            <p className="text-lg font-bold text-revi-navy-800">{stats.count}</p>
          </div>
        </div>
        <div className="flex items-center gap-3 rounded-xl border border-gray-100 bg-white p-4 shadow-sm">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-revi-gold/20 text-lg">
            💰
          </div>
          <div>
            <p className="text-xs text-gray-400">Total value at risk</p>
            <p className="text-lg font-bold text-revi-navy-800">${stats.totalAtRisk.toFixed(0)}</p>
          </div>
        </div>
        <div className="flex items-center gap-3 rounded-xl border border-gray-100 bg-white p-4 shadow-sm">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-revi-coral/10 text-lg">
            ⭐
          </div>
          <div>
            <p className="text-xs text-gray-400">High value (offer tier)</p>
            <p className="text-lg font-bold text-revi-navy-800">{stats.highValue}</p>
          </div>
        </div>
      </div>

      <div className="mb-6">
        <HowItWorks
          title="Win-back pipeline"
          steps={[
            "Every customer's recency is compared to their own historical order cadence, not a fixed day count, to flag who's faded.",
            "Faded customers are ranked by value-at-risk: historical spend scaled by how likely they were a repeat customer.",
            "A rule-based offer tier is picked from value-at-risk, so high-value customers get a real discount and low-value one-timers don't.",
            "An LLM (Groq / Llama 3.3) writes a personalized message grounded in that customer's real favorite item and restaurant, then a grounding guard verifies it.",
            "The search box above lets an LLM translate a plain-English question into a structured filter (category, spend tier, recency). The LLM only picks filter values from an allowed list; the actual filtering runs as real code, so results are always a subset of the real faded-customer list.",
          ]}
        />
      </div>

      <div className="mb-6 rounded-xl border border-gray-100 bg-white p-4 shadow-sm">
        <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-400">
          Ask in plain English
        </p>
        <form onSubmit={runSearch} className="flex gap-2">
          <input
            type="text"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder="e.g. customers who love burgers and are high value"
            className="flex-1 rounded-lg border border-gray-200 px-3 py-2 text-sm focus:border-revi-coral focus:outline-none"
          />
          <button
            type="submit"
            disabled={searching}
            className="gradient-revi-primary rounded-lg px-4 py-2 text-sm font-semibold text-white shadow-sm disabled:opacity-50"
          >
            {searching ? "Searching..." : "Search"}
          </button>
          {searchResult && (
            <button
              type="button"
              onClick={clearSearch}
              className="rounded-lg border border-gray-200 px-3 py-2 text-sm font-medium text-gray-500 hover:border-revi-coral/40"
            >
              Clear
            </button>
          )}
        </form>
        {searchError && <p className="mt-2 text-xs text-red-600">{searchError}</p>}
        {searchResult && !searchError && (
          <div className="mt-2 flex flex-wrap items-center gap-1.5 text-xs text-gray-500">
            <span>An LLM turned that into:</span>
            {activeFilters.length === 0 ? (
              <span className="rounded-full bg-gray-100 px-2 py-0.5">no filters matched, showing everyone</span>
            ) : (
              activeFilters.map(([key, value]) => (
                <span key={key} className="rounded-full bg-revi-coral/10 px-2 py-0.5 text-revi-coral">
                  {key.replace(/_/g, " ")}: {String(value)}
                </span>
              ))
            )}
            <span>· {searchResult.results.length} matched</span>
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-5">
        <div className="lg:col-span-3">
          <div className="space-y-2">
            {displayedCustomers.length === 0 && (
              <div className="rounded-xl border border-dashed border-gray-200 p-6 text-center text-sm text-gray-400">
                No faded customers match that search.
              </div>
            )}
            {displayedCustomers.map((c) => (
              <button
                key={c.customer_id}
                onClick={() => selectCustomer(c.customer_id)}
                className={`flex w-full items-center gap-3 rounded-xl border bg-white p-3.5 text-left shadow-sm transition hover:border-revi-coral hover:shadow-md ${
                  selectedId === c.customer_id ? "border-revi-coral bg-revi-coral/5" : "border-gray-100"
                }`}
              >
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-revi-navy-800/5 text-sm font-bold text-revi-navy-700">
                  {c.name.charAt(0)}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="font-medium text-revi-navy-800">{c.name}</div>
                  <div className="truncate text-xs text-gray-400">
                    {c.matched_item_name ?? "no favorite yet"}
                    {c.matched_category && <span className="text-revi-coral"> ({c.matched_category})</span>}
                    {" · "}
                    {c.recency_days}d ago · {c.num_orders} orders
                  </div>
                </div>
                <div className="shrink-0 text-right">
                  <div className="font-semibold text-revi-navy-700">${c.value_at_risk.toFixed(2)}</div>
                  <div className="text-xs text-gray-400">at risk</div>
                </div>
              </button>
            ))}
          </div>
        </div>

        <div className="lg:col-span-2">
          <div className="sticky top-4">
            {!selected && (
              <div className="rounded-xl border border-dashed border-gray-200 p-6 text-center text-sm text-gray-400">
                Select a customer to generate a win-back campaign.
              </div>
            )}

            {selected && (
              <div className="space-y-4">
                <div className="rounded-xl border border-gray-100 bg-white p-4 shadow-sm">
                  <h3 className="font-semibold text-revi-navy-800">{selected.name}</h3>
                  <p className="text-xs text-gray-500">
                    {selected.num_orders} orders · avg ${selected.avg_spend.toFixed(2)} · {selected.spend_tier} spend
                    tier
                  </p>
                </div>

                {loadingCampaign && (
                  <div className="rounded-xl border border-gray-100 bg-white p-4 text-sm text-gray-400 shadow-sm">
                    Generating campaign...
                  </div>
                )}

                {error && (
                  <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-600">
                    {error}
                  </div>
                )}

                {!loadingCampaign && campaign && (
                  <div className="overflow-hidden rounded-xl border border-gray-100 bg-white shadow-md">
                    <div className="gradient-revi-primary flex items-center justify-between px-5 py-2.5">
                      <span className="text-xs font-semibold uppercase tracking-wide text-white">
                        Win-back campaign
                      </span>
                      <span className="flex items-center gap-1 text-xs text-white/90">
                        {CHANNEL_ICON[campaign.channel] ?? "✉️"} {campaign.channel}
                      </span>
                    </div>
                    <div className="p-5">
                      <span
                        className={`mb-2 inline-block rounded-full px-2 py-0.5 text-xs font-semibold ${TIER_STYLES[campaign.offer_tier] ?? ""}`}
                      >
                        {campaign.offer_tier} tier offer
                      </span>
                      <p className="text-lg font-bold leading-snug text-revi-navy-800">{campaign.subject}</p>
                      <p className="mt-2 text-sm text-gray-600">{campaign.body}</p>
                      <p className="mt-3 text-sm font-semibold text-revi-coral">{campaign.suggested_offer}</p>
                    </div>
                  </div>
                )}

                {!loadingCampaign && campaign && (
                  <button
                    onClick={() => generateCampaign(selected.customer_id)}
                    className="w-full rounded-lg border border-revi-coral px-4 py-2 text-sm font-semibold text-revi-coral hover:bg-revi-coral/5"
                  >
                    Regenerate
                  </button>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
