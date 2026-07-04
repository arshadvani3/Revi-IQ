# Revi IQ

A working demo built for a Junior AI Engineer application at [Revi](https://getrevi.com), a restaurant POS + kiosk + loyalty platform. It's a portfolio project, not production software, but it runs end to end with real AI calls, not mockups.

## The pitch

Revi's whole promise is using order data to make diners spend more and come back more. This project builds the brain that does both.

It learns each customer's taste from their order history once, then powers two things off that same understanding:

1. **Kiosk upsell**, an in-the-moment suggestion while a diner is ordering
2. **Win-back marketing**, a personalized message to customers who've gone quiet

One shared customer-profiling foundation, two revenue levers Revi already sells. That's the architectural bet this whole project is making: not two disconnected demos that happen to live in the same repo, but one brain with two outputs.

## Try it in two minutes

Both views below are fully clickable, backed by a real API, with a real LLM behind the copy.

**Kiosk tab**: pick a restaurant, pick a demo diner (or leave it as "new/anonymous" to see cold-start handling), tap a few menu items into the cart. Watch the orange card on the right update live with a personalized suggestion. Check "Explain this suggestion" to see the math behind it.

**Marketing tab**: see a ranked list of customers who've stopped ordering, worst-at-risk first. Click one to generate a win-back message. Try the "Ask in plain English" search box with something like *"customers who love burgers and are high value"* and watch an LLM turn that into a real filter.

## Screenshots

**Kiosk: live upsell as the cart changes**
![Kiosk upsell](docs/screenshots/kiosk_upsell.png)

**Kiosk: explain panel, the ranking math behind the suggestion**
![Kiosk explain panel](docs/screenshots/kiosk_explain.png)

**Marketing: win-back campaign generated from real customer history**
![Marketing win-back campaign](docs/screenshots/marketing_campaign.png)

**Marketing: plain-English search over the faded-customer list**
![Marketing natural language search](docs/screenshots/marketing_search.png)

## Architecture

```
                    DEMO UI (React + Tailwind, Revi brand colors)
         Kiosk view (diner)              Marketing dashboard (owner)
                |                                    |
    LEVER 1: Upsell                    LEVER 2: Win-back + LLM search
    EV ranking + LLM phrasing          churn signal + LLM campaign copy
                |                                    |
                    FOUNDATION: Customer Profiling Engine
            synthetic order data, per-customer profiles,
            item embeddings, co-occurrence matrix
```

The foundation is the point. Both levers are read-only consumers of it; neither one computes its own customer understanding from scratch.

### The foundation

A seeded synthetic data generator produces 5 restaurants, ~54 menu items, 400 customers, and roughly 4,500 orders spanning 6 months. Realistic patterns are baked in on purpose, not left to random chance: regulars vs. one-timers, favorite-item clustering, item co-occurrence (tacos pair with horchata, burgers pair with fries), time-of-day patterns (coffee skews morning), and a labeled subset of customers who've gone quiet.

On top of that, a profiling engine computes, per customer: favorite items, favorite category, average spend, spend tier, order frequency, recency, a churn-risk flag, preferred time of day, and home restaurant. An item-intelligence layer adds sentence-transformer embeddings per menu item and a global co-occurrence matrix.

Code: `backend/app/data/generate.py`, `backend/app/core/profiles.py`, `backend/app/core/item_intelligence.py`

### Lever 1: kiosk upsell

Candidate items come from co-occurrence with the current cart, biased toward the customer's known favorites, broadened with embeddings when history is thin. Candidates are ranked by expected value:

```
EV = P(accept) x price
P(accept) = 0.5 x co_occurrence + 0.3 x personal_affinity + 0.2 x category_fit
```

Every term in that formula is a real, inspectable number, not a black box. The "explain" toggle in the Kiosk view shows the full ranked list with each component broken out. The top-ranked item is handed to an LLM (Groq, Llama 3.3 70B) to phrase a natural kiosk line. The LLM never chooses the item or the price, only the words around them.

Code: `backend/app/core/upsell.py` (ranking), `backend/app/core/upsell_phrasing.py` (LLM + grounding guard)

### Lever 2: win-back marketing

A customer is flagged as faded when their current gap since last order is meaningfully longer than their own historical ordering cadence, not a fixed day count. A weekly regular going quiet for three weeks is a much stronger signal than an occasional visitor doing the same, and the churn flag reflects that.

Faded customers are ranked by value-at-risk (historical spend scaled by how likely they were a repeat customer). A rule-based offer tier picks a sensible discount from that value, so a high-value regular gets a real discount and a low-value one-timer doesn't get 20% off for nothing. An LLM writes the campaign copy, grounded in that customer's real favorite item, real home restaurant, and the offer already chosen.

Code: `backend/app/core/churn.py` (segmentation + offer tiers), `backend/app/core/campaign.py` (LLM + grounding guard)

### Bonus: natural language search over the faded-customer list

Typing a plain-English question like *"who loves boba and hasn't ordered in a month"* into the Marketing view calls an LLM that translates it into a structured filter (category, spend tier, recency window), drawn only from an allowed list of real values. The actual filtering runs as ordinary Python code against the real customer list. The LLM proposes structure; it never sees or touches the results directly, so there's nothing for it to hallucinate a match out of.

Code: `backend/app/core/churn_search.py`

### Grounding, the discipline behind every LLM call

Every LLM call in this project passes through a validation step before its output is trusted:

- **Upsell phrasing**: rejects any output that mentions a price other than the one it was given, or that never actually names the suggested item.
- **Campaign copy**: rejects any output that doesn't mention the customer's real favorite item and real restaurant, or that mentions a discount number other than the one it was given.
- **Search filters**: drops any category, restaurant, or spend tier the model returns that isn't in the allowed list, rather than trusting it outright.

Anything rejected falls back to a deterministic template, so the demo never shows something hallucinated. This is real code, not a comment, sitting right next to each LLM call, and it's the same discipline applied three times in three different places.

### Cold start

A new or anonymous diner has no profile to read from. Candidate generation falls back to pure co-occurrence, and if that's thin too, overall item popularity. Nothing crashes, nothing returns empty. Try it yourself: leave the Kiosk diner picker on "New / anonymous diner."

## Tech stack

- **Backend:** Python, FastAPI
- **LLM:** Groq API, Llama 3.3 70B, structured JSON output, temperature tuned per task (low for upsell phrasing, higher for campaign warmth, zero for search-query parsing)
- **ML:** sentence-transformers for item embeddings, pandas/numpy for profiling and co-occurrence
- **Data:** seeded synthetic generator, held in memory, no database needed for a demo this size
- **Frontend:** React, TypeScript, Vite, Tailwind, Revi's actual brand colors pulled from getrevi.com's live CSS bundle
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

This dumps a regular customer, a faded customer, a one-timer, the top co-occurrence pairs, and the top faded customers by value-at-risk, so the patterns can be eyeballed for realism before trusting anything built on top of them. This was the actual verification step used while building, not an afterthought.

## A note on the data

Every restaurant, menu item, customer, and order in this project is synthetic, generated by a seeded script for reproducibility. No real Revi data was used or accessed at any point. The UI labels this clearly ("Synthetic data, portfolio demo" badge on both views). Any numbers shown (spend, value-at-risk, order counts) describe the synthetic dataset, not real business metrics.

## What's next / what I'd change for production

- Real order data behind a proper database instead of in-memory JSON.
- A/B test the upsell against a no-upsell control to measure actual lift, not just a plausible EV formula.
- Offline evaluation of accept-rate on held-out historical data before trusting the ranking in production.
- Guardrails at scale: rate limiting on LLM calls, monitoring the grounding-guard rejection rate as a live signal that something's off with the model or the prompt.
- Semantic menu search on the Kiosk side ("something spicy and cheap"), using the item embeddings that already exist for cold-start broadening.
- Auth and PII handling, neither of which this demo needs since the data is synthetic.

## Why this project, why this shape

This was built to show two things at once: LLM engineering (prompt design, structured output, grounding real model output against real data, three separate integrations doing three different jobs) as the primary skill, and classic ML competence (embeddings, co-occurrence, an explainable expected-value ranking, a relative churn signal) as supporting depth. The product shape isn't incidental either, it maps directly onto Revi's actual two headline features, built on the shared foundation that Revi's own pitch is built on.
