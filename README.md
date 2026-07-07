# Revi IQ

**Live demo: [revi-iq.vercel.app](https://revi-iq.vercel.app)**

A portfolio project demonstrating LLM engineering and applied ML, built around a restaurant-network product concept. It's a technical demo, not production software, but it runs end to end with real AI calls, not mockups.

The product concept is inspired by [Revi](https://getrevi.com), a restaurant POS + kiosk + loyalty platform. Revi's brand palette (the warm orange/coral used throughout this UI) was pulled directly from getrevi.com's live CSS bundle. Everything else here, the code, the data, the architecture, is original work built for this demo.

## The pitch

A restaurant network's real advantage isn't any single location, it's understanding a customer's taste well enough to act on it everywhere: suggest the right add-on while they're ordering, point them to a restaurant in the network they haven't tried yet, and win them back if they go quiet.

This project builds that customer-taste understanding once, then powers three things off the same foundation:

1. **Kiosk upsell**, an in-the-moment suggestion while a diner is ordering
2. **Cross-restaurant discovery**, recommending restaurants in the network a customer hasn't tried but would likely love
3. **Win-back marketing**, a personalized message to customers who've gone quiet

One shared customer-profiling foundation, three levers built on top of it. That's the architectural bet this whole project makes: not three disconnected demos that happen to share a repo, but one taste model with three outputs.

## Try it in three minutes

All three views are fully clickable, backed by a real API, with a real LLM behind the copy.

**Kiosk tab**: pick a restaurant, pick a demo diner (or leave it as "new/anonymous" to see cold-start handling), tap a few menu items into the cart. Watch the orange card on the right update live with a personalized suggestion. Check "Explain this suggestion" to see the math behind it.

**Discover tab**: pick a diner and see a restaurant in the network they haven't visited, with a grounded reason why they'd like it. Check "Explain this recommendation" to see the taste-match and collaborative-filtering scores behind the pick.

**Marketing tab**: the top 5 customers most at risk of churning show up as quick-pick chips, with the rest of the faded-customer list in a searchable dropdown below. Pick one to generate a win-back message. Try the "Ask in plain English" search box with something like *"customers who love burgers and are high value"* and watch an LLM turn that into a real filter, narrowing both the chips and the dropdown.

## Screenshots

**Kiosk: live upsell as the cart changes**
![Kiosk upsell](docs/screenshots/kiosk_upsell.png)

**Kiosk: explain panel, the ranking math behind the suggestion**
![Kiosk explain panel](docs/screenshots/kiosk_explain.png)

**Discover: a restaurant recommendation grounded in real taste data**
![Discover recommendation](docs/screenshots/discover_recommendation.png)

**Discover: explain panel, the taste-match and collaborative-filtering breakdown**
![Discover explain panel](docs/screenshots/discover_explain.png)

**Marketing: win-back campaign generated from real customer history**
![Marketing win-back campaign](docs/screenshots/marketing_campaign.png)

**Marketing: plain-English search over the faded-customer list**
![Marketing natural language search](docs/screenshots/marketing_search.png)

**Trust & Safety panel: how the reliability layer is surfaced in the UI**
![Trust and safety panel](docs/screenshots/trust_and_safety.png)

## Architecture

```
                DEMO UI (React + Tailwind, Revi-inspired brand colors)
   Kiosk (diner)        Discover (diner)        Marketing (owner)
        |                     |                       |
  LEVER 1: Upsell      LEVER 3: Discovery      LEVER 2: Win-back + LLM search
  EV ranking +         taste-vector +          churn signal +
  LLM phrasing         collaborative match     LLM campaign copy
        |                     |                       |
              FOUNDATION: Customer Profiling Engine
      synthetic order data, per-customer profiles,
      item embeddings, co-occurrence matrix, taste vectors
                            |
              RELIABILITY LAYER (wraps all three levers)
      unified grounding validator, dietary/allergen hard filter,
                    offline eval harness
```

The foundation is the point. All three levers are read-only consumers of it; none of them computes its own customer understanding from scratch. The reliability layer wraps every LLM call the same way, regardless of which lever is calling it.

### The foundation

A seeded synthetic data generator produces 5 restaurants, ~56 menu items, 400 customers, and roughly 4,500 orders spanning 6 months. Realistic patterns are baked in on purpose, not left to random chance: regulars vs. one-timers, favorite-item clustering, item co-occurrence (tacos pair with horchata, burgers pair with fries), time-of-day patterns (coffee skews morning), a labeled subset of customers who've gone quiet, and taste-clustered restaurant visit patterns (most customers stick to 1-2 restaurants within one taste cluster, savory, sweet, or light, so there's a genuine unvisited network for discovery to recommend into).

On top of that, a profiling engine computes, per customer: favorite items, favorite category, average spend, spend tier, order frequency, recency, a churn-risk flag, preferred time of day, home restaurant, taste cluster, and an optional dietary restriction. An item-intelligence layer adds sentence-transformer embeddings per menu item and a global co-occurrence matrix. A discovery layer builds a taste vector per customer and per restaurant by aggregating those same item embeddings, no parallel embedding system.

Code: `backend/app/data/generate.py`, `backend/app/core/profiles.py`, `backend/app/core/item_intelligence.py`, `backend/app/core/discovery.py`

### Lever 1: kiosk upsell

Candidate items come from co-occurrence with the current cart, biased toward the customer's known favorites, broadened with embeddings when history is thin. Candidates are ranked by expected value:

```
EV = P(accept) x price
P(accept) = 0.5 x co_occurrence + 0.3 x personal_affinity + 0.2 x category_fit
```

Every term in that formula is a real, inspectable number, not a black box. The "explain" toggle in the Kiosk view shows the full ranked list with each component broken out. The top-ranked item is handed to an LLM (Groq, Llama 3.3 70B) to phrase a natural kiosk line. The LLM never chooses the item or the price, only the words around them.

Code: `backend/app/core/upsell.py` (ranking), `backend/app/core/upsell_phrasing.py` (LLM + grounding)

### Lever 2: win-back marketing

A customer is flagged as faded when their current gap since last order is meaningfully longer than their own historical ordering cadence, not a fixed day count. A weekly regular going quiet for three weeks is a much stronger signal than an occasional visitor doing the same, and the churn flag reflects that.

Faded customers are ranked by value-at-risk (historical spend scaled by how likely they were a repeat customer). A rule-based offer tier picks a sensible discount from that value, so a high-value regular gets a real discount and a low-value one-timer doesn't get 20% off for nothing. An LLM writes the campaign copy, grounded in that customer's real favorite item, real home restaurant, and the offer already chosen.

A plain-English search box lets an LLM translate a question like *"who loves boba and hasn't ordered in a month"* into a structured filter (category, spend tier, recency window), drawn only from an allowed list of real values. The actual filtering runs as ordinary Python code; the LLM proposes structure and never touches results directly.

Code: `backend/app/core/churn.py` (segmentation + offer tiers), `backend/app/core/campaign.py` (LLM + grounding), `backend/app/core/churn_search.py` (natural language filter)

### Lever 3: cross-restaurant discovery

The network lever. A customer's taste vector is the frequency-weighted average of the embeddings of every item they've ordered. A restaurant's taste vector is the popularity-weighted average of its menu's item embeddings. Both live in the same embedding space already built for item intelligence, no separate model.

Restaurants the customer hasn't visited are ranked by:

```
DiscoveryScore = 0.7 x cosine_similarity(customer_taste, restaurant_taste) + 0.3 x collaborative_score
```

`collaborative_score` is the fraction of the customer's 10 nearest taste-neighbors (by cosine similarity, brute-force over 400 customers, no ANN index needed at this scale) who have actually visited that restaurant, a real, computable "customers similar to you also loved this place" signal. An LLM writes a short reason for the top pick, grounded in the customer's real favorite item and the restaurant's real hero item (its most popular menu item). A new or thin-history diner falls back to network-popular restaurants, lightly biased toward their one known preference, so cold start never crashes or returns empty.

Code: `backend/app/core/discovery.py` (taste vectors + ranking), `backend/app/core/discovery_phrasing.py` (LLM + grounding)

### The reliability layer

Every lever's LLM output routes through one shared grounding validator (`backend/app/core/reliability/grounding.py`) instead of each lever hand-rolling its own checks. It rejects any output that mentions a price, percentage, item name, or restaurant name not present in what was actually handed to the model, with hard length caps as a guard against the model going off-script. Anything rejected falls back to a deterministic template, so the demo never shows something hallucinated, and the API response always says whether the copy came from the model (`"source": "llm"`) or the fallback (`"source": "template_fallback"`).

A separate hard filter (`backend/app/core/reliability/dietary_filter.py`) handles dietary and allergen safety. A subset of customers carry an optional dietary restriction (vegetarian, contains-nuts, contains-dairy, gluten-free), and a subset of menu items carry matching tags. The filter runs before ranking, as real code, not a prompt instruction the model could ignore: a nut-restricted customer's candidate list has nut items removed before any scoring happens, even when a nut item would otherwise be the single highest co-occurrence match in their cart. This is directly testable and verified in this repo's build history.

An offline eval harness (`backend/eval/`) measures recommendation quality without touching the UI or making live LLM calls. For upsell, it holds out the last item from historical multi-item orders and checks whether the recommender would have predicted it. For discovery, it holds out one visited restaurant from customers who visit two, and checks whether discovery ranking would have surfaced it. Run it yourself:

```bash
cd backend && source .venv/bin/activate
python -m eval.run_all
```

This prints a metrics table and writes `eval/results.json`. On the seeded dataset in this repo: upsell hit-rate@1 around 40%, recall@3 around 61%; discovery recall@1 around 91%, recall@3 100%. `eval/README.md` explains exactly what these numbers do and don't prove, including the honest caveat that they're a proxy on synthetic data, not a production accuracy claim.

### Cold start

A new or anonymous diner has no profile to read from. Upsell candidate generation falls back to pure co-occurrence, and if that's thin too, overall item popularity. Discovery falls back to network-popular restaurants biased toward whatever single preference signal exists. Nothing crashes, nothing returns empty. Try it yourself: leave the Kiosk diner picker on "New / anonymous diner."

## Tech stack

- **Backend:** Python, FastAPI
- **LLM:** Groq API, Llama 3.3 70B, structured JSON output, temperature tuned per task (low for upsell phrasing, moderate for discovery reasons, higher for campaign warmth, zero for search-query parsing)
- **ML:** sentence-transformers for item and taste-vector embeddings, pandas/numpy for profiling, co-occurrence, and collaborative filtering
- **Data:** seeded synthetic generator, held in memory, no database needed for a demo this size
- **Frontend:** React, TypeScript, Vite, Tailwind
- **Packaging:** Docker + docker-compose

## Running it

### Docker Compose (recommended)

```bash
cp .env.example .env    # add your GROQ_API_KEY
docker-compose up --build
```

Frontend at `http://localhost:5173`, backend at `http://localhost:8000`.

Without a `GROQ_API_KEY`, everything still works end to end, falling back to deterministic templates instead of live LLM calls. You'll see `"source": "template_fallback"` in the API responses when this happens, so it's never silent.

### Running locally without Docker

Backend:
```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # add your GROQ_API_KEY
python -m app.data.generate    # generates the seeded dataset once
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Frontend:
```bash
cd frontend
npm install
cp .env.example .env    # VITE_API_URL, defaults to localhost:8000
npm run dev
```

## Verifying the foundation is sound

```bash
cd backend && source .venv/bin/activate
python -m app.core.sanity_check
```

This dumps a regular customer, a faded customer, a one-timer, the top co-occurrence pairs, the top faded customers by value-at-risk, taste cluster distribution, and dietary tag coverage, so the patterns can be eyeballed for realism before trusting anything built on top of them. This was the actual verification step used while building, not an afterthought.

## A note on the data

Every restaurant, menu item, customer, and order in this project is synthetic, generated by a seeded script for reproducibility. No real business data was used or accessed at any point. The UI labels this clearly with a "synthetic data, portfolio demo" badge. Any numbers shown (spend, value-at-risk, order counts, eval metrics) describe the synthetic dataset, not real business metrics.

## What's next / what I'd change for production

- Real order data behind a proper database instead of in-memory JSON.
- Real accept/reject logs from live upsell and discovery prompts instead of the eval harness's held-out-history proxy, which is a reasonable stand-in but not ground truth.
- A/B test the upsell and discovery levers against no-recommendation controls to measure actual lift, not just a plausible scoring formula.
- Collaborative filtering at a scale beyond brute-force cosine similarity over a few hundred customers, an approximate nearest-neighbor index once the customer base is large.
- Dietary and allergen tags sourced from a real POS or menu management system instead of hand-authored synthetic tags, plus a stricter legal/safety review before trusting a filter like this with real allergy data.
- Guardrails at scale: rate limiting on LLM calls, monitoring the grounding-validator rejection rate as a live signal that something's off with the model or a prompt.
- Auth and PII handling, neither of which this demo needs since the data is synthetic.

## Why this project, why this shape

This was built to show two things at once: LLM engineering as the primary skill (prompt design, structured output, and grounding model output against real data across five separate integrations, upsell phrasing, campaign copy, natural-language search parsing, discovery reasoning, and the shared validator wrapping all of them), and classic ML competence as supporting depth (embeddings, co-occurrence, collaborative filtering, an explainable expected-value ranking, and a relative churn signal).

The product shape isn't incidental either. Three levers reading from one shared taste model, instead of three disconnected features, is the actual architectural bet: that understanding a customer once is worth more than solving each problem in isolation. The reliability layer exists because a recommendation system that occasionally hallucinates a price or ignores an allergy isn't demo-ready, it's a liability, and building it in from the start is part of the engineering, not an afterthought bolted on at the end.
