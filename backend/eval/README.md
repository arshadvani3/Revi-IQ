# Offline eval

Run from `backend/`:

```bash
python -m eval.run_all
```

Prints a metrics table and writes `results.json` in this directory. Seeded and reproducible: the same synthetic dataset (seed 42) produces the same numbers every run.

## What each metric means

**Upsell hit rate @1 / recall @3.** For every historical order with 2+ items, we hold out the last item and ask the same ranking function the API uses to predict an add-on from the rest of the cart. Hit rate @1 is how often the held-out item is the #1 ranked candidate. Recall @3 is how often it's anywhere in the top 3.

**Upsell avg EV.** The average expected value (`P(accept) * price`) of the #1 ranked candidate across the sample, the same number the kiosk explain panel shows.

**Discovery recall @1 / @3.** For every customer who visits 2 restaurants, we hold out their secondary restaurant, rebuild their taste vector using only the primary restaurant's orders, and check whether discovery ranking would have surfaced the held-out restaurant in the top 1 or top 3.

## What these numbers are not

These are proxy metrics on synthetic, seeded data, not a production accuracy claim.

"The customer ordered this item alongside the rest of their cart" is a stand-in for "the customer would have accepted this as an upsell suggestion." Those are not the same thing. A customer adding fries to a burger order doesn't prove they'd have clicked an "add fries?" prompt on a kiosk screen, it just means fries were part of what they eventually bought. The real signal a production system would want is actual accept/reject logs from live upsell prompts, or a proper A/B test against a no-upsell control.

Same caveat for discovery: "the customer visited restaurant X" is a stand-in for "discovery would have correctly recommended X before they ever went." It's a reasonable proxy given the sparse, taste-clustered visit patterns baked into the synthetic generator, but it's still a proxy, not ground truth.

Both evals also run against the same synthetic data the recommenders were tuned against, so there's no held-out real-world validation set here. In production, we'd want a genuinely separate evaluation period, ideally with real accept/reject or visit outcomes, not order history alone.
