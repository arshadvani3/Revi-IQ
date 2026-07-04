# MASTER_PLAN.md — Claude Code Build Prompt for Revi IQ

> Paste this whole file as the opening instruction to Claude Code. Read `docs/PDR.md` alongside it — the PDR is the source of truth for *what* and *why*; this file is the source of truth for *how you build it*.

---

## Your role

You are building **Revi IQ**, a portfolio project for a Junior AI Engineer application at Revi (getrevi.com, a restaurant POS + kiosk + loyalty platform). Read `docs/PDR.md` in full before writing any code. Build the whole thing end to end, working, seeded, and deterministic. Prioritize a clean, honest, demoable result over feature sprawl.

The core idea you must preserve: **one shared customer-profiling foundation powers two revenue levers** — kiosk upsell and win-back marketing. Do not build two disconnected features; build the foundation once and have both levers read from it. That architecture *is* the point.

## Build principles (non-negotiable)

1. **Ground every LLM output.** No hallucinated menu items, prices, restaurants, or order history. After every LLM call, validate the output against the input data and reject/repair anything that references data not passed in. This validation must be real code, not a comment.
2. **Deterministic demo.** Seed all randomness. The synthetic data and the demo path must produce the same result on every run.
3. **Explainable ML.** The recommender's ranking (expected value = P(accept) × price) must be transparent and inspectable, not a black box. Expose the reasoning via an "explain" endpoint/panel.
4. **Handle cold start.** Anonymous/new diners with no history must get a graceful fallback (co-occurrence + popularity). Do not crash or return empty.
5. **Honest framing.** Label synthetic data as synthetic in the UI and README. Do not present fabricated numbers as real metrics.
6. **LLM-forward, ML-supported.** The LLM work (phrasing, campaign generation, structured output, grounding) is the star. The recommender is solid supporting depth. Weight polish accordingly.

## Tech stack (use exactly this unless you hit a hard blocker)

- Backend: Python 3.11, FastAPI, uvicorn.
- LLM: Groq API, model `llama-3.3-70b-versatile`. Read `GROQ_API_KEY` from env. Use structured JSON output. Low temperature (~0.2) for upsell phrasing, moderate (~0.6) for marketing copy.
- ML: sentence-transformers (`all-MiniLM-L6-v2`) for item embeddings; pandas + numpy for profiles and co-occurrence; scikit-learn only if needed for accept-probability.
- Data: seeded synthetic generator → CSV/JSON on disk, loaded into memory. SQLite optional, only if it simplifies things.
- Frontend: React 18 + TypeScript + Vite + Tailwind. Revi brand palette (see below).
- Packaging: Docker + docker-compose. One-command run. Clear README.

## Revi brand palette

Revi's branding is a warm orange/coral primary on charcoal + clean white. **Before finalizing the UI, fetch getrevi.com and extract the exact hex values** (primary orange/coral, dark text, background). If you cannot extract them, use these close approximations and leave a clear TODO to swap: primary `#FF5A2C` (warm coral-orange), dark `#1A1A1A`, off-white `#FAFAF8`, accent neutral `#6B7280`. The UI should feel like it could live inside Revi's product.

## Build order — do these in sequence, verify each before moving on

### Phase 1 — Foundation (must be solid before anything else)
- Synthetic data generator (`data/generate.py`), seeded:
  - ~5 restaurants (taco truck, boba shop, burger joint, poke bowl, coffee cart), each a small menu (8–15 items) with name, category, price.
  - ~300–500 customers, order histories of 1–40 orders over ~6 months.
  - Bake in realistic patterns: regulars vs one-timers, favorite clustering, item co-occurrence (e.g. tacos+horchata), time-of-day patterns (coffee AM), and a labeled subset of "faded" customers (no recent orders) for Lever 2 to find.
- Profiling engine: per-customer profile (favorites, favorite category, avg spend, spend tier, orders/month, recency days, churn_risk flag relative to their own cadence, preferred time of day, home restaurant).
- Item intelligence: sentence-transformer embeddings per menu item; global co-occurrence matrix.
- **Verify:** dump a few profiles and confirm they look realistic (a regular has high frequency + clear favorites; a faded customer is flagged; co-occurrence shows sensible pairs). Write a quick sanity script.

### Phase 2 — Lever 1: Kiosk Upsell (backend)
- Candidate generation: co-occurring items with current cart, minus items in cart, biased by customer favorites/category; embeddings broaden candidates on thin history.
- EV ranking: `EV = P(accept) × price`, where P(accept) is an explainable function of co-occurrence strength + personal affinity + category fit. Document the formula. Pick top 1.
- LLM phrasing: Groq call → structured `{ item, price, headline, subtext }`, grounded strictly in passed data, temp ~0.2.
- Grounding guard: reject/repair any output referencing an item or price not in the input.
- Cold-start fallback for anonymous diners.
- Endpoints: `POST /upsell` (cart + optional customer_id → upsell card) and `GET /upsell/explain` (the EV ranking behind it).
- **Verify** via API calls with a regular, a new diner, and an edge case (empty cart).

### Phase 3 — Lever 2: Win-Back Marketing (backend)
- Segment faded customers from the churn signal; rank by value-at-risk (historical spend × repeat likelihood).
- LLM generation: for a selected customer, structured `{ subject, body, suggested_offer, channel }`, grounded in real profile (actual favorite item, home restaurant), temp ~0.6.
- Offer logic: rule-based discount tier by value-at-risk (documented; no lavish offers to low-value one-timers).
- Grounding guard: promo may only reference items/restaurants in that customer's real history.
- Endpoints: `GET /churn/list` (ranked faded customers) and `POST /campaign` (customer_id → generated campaign; supports regenerate).
- **Verify** via API with a high-value faded customer and a low-value one; confirm offers differ sensibly and copy is grounded.

### Phase 4 — Frontend (React + Tailwind, Revi colors)
- Two views: **Kiosk** (diner) and **Marketing** (owner), tabbed.
- Kiosk: pick a demo customer or "new diner", browse menu, add to cart, live upsell card updates as cart changes, "explain" toggle reveals EV ranking.
- Marketing: table of faded customers ranked by value-at-risk; click one → generate personalized campaign; preview + regenerate.
- A small "How this works" panel on each view (plain-language pipeline summary).
- Label data as synthetic.
- No dead buttons on the demo path.

### Phase 5 — Polish
- README leading with the pitch and the shared-foundation insight; screenshots; one-command run; honest synthetic-data note.
- docker-compose for backend + frontend. Seed determinism verified.
- Explain panels wired. "How it works" copy in place.
- Quick pass for dead ends, console errors, and grounding-guard coverage.

## Definition of done

- `docker-compose up` (or a documented one-command equivalent) brings up a working demo.
- Both surfaces are fully clickable; the happy path has no dead buttons and no console errors.
- Every LLM output passes a real grounding-validation step.
- Cold start works; edge cases don't crash.
- Data is seeded and deterministic; clearly labeled synthetic.
- README tells the story clearly and honestly, with screenshots and run instructions.

## Interview-readiness notes (bake these into the code/README so they're defensible)

- Be ready to explain: why one shared foundation instead of two features; the EV ranking formula; how grounding validation works; how cold start is handled; what you'd change for production (real data, a DB, A/B testing the upsell, offline eval of accept-rate, guardrails at scale).
- Keep the code readable. An interviewer may open it live. Comment the non-obvious ML/LLM parts.
- Prefer clarity over cleverness everywhere.

## Communication preferences (the person you're building for)

- No em dashes in generated copy/README.
- Concise, human-sounding prose. Project-led framing. Direct and honest over hedged.

Build it. Start with Phase 1 and verify the foundation before moving on.
