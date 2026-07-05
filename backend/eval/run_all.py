"""Runs both offline evals, prints a metrics table, and writes results.json.

Run from backend/: python -m eval.run_all
"""

import json
from datetime import datetime
from pathlib import Path

from eval.discovery_eval import run as run_discovery_eval
from eval.upsell_eval import run as run_upsell_eval

RESULTS_PATH = Path(__file__).resolve().parent / "results.json"
SEED = 42  # matches backend/app/data/generate.py, reproducible given the seeded dataset


def print_table(upsell_result: dict, discovery_result: dict):
    print("=" * 60)
    print("REVI IQ OFFLINE EVAL RESULTS (proxy metrics on synthetic data)")
    print("=" * 60)
    print()
    print("Upsell (Lever 1): predict held-out cart item")
    print(f"  sample size:    {upsell_result['sample_size']}")
    print(f"  hit rate @1:    {upsell_result['hit_rate_at_1']:.2%}")
    print(f"  recall @3:      {upsell_result['recall_at_3']:.2%}")
    print(f"  avg EV of #1:   ${upsell_result['avg_ev']:.2f}")
    print()
    print("Discovery (Lever 3): predict held-out visited restaurant")
    print(f"  sample size:    {discovery_result['sample_size']}")
    print(f"  recall @1:      {discovery_result['recall_at_1']:.2%}")
    print(f"  recall @3:      {discovery_result['recall_at_3']:.2%}")
    print()
    print("These are proxy metrics on seeded synthetic data, not production")
    print("accuracy numbers. See eval/README.md for what they mean and their limits.")


def run():
    upsell_result = run_upsell_eval()
    discovery_result = run_discovery_eval()

    print_table(upsell_result, discovery_result)

    results = {
        "seed": SEED,
        "generated_at": datetime.now().isoformat(),
        "upsell": upsell_result,
        "discovery": discovery_result,
    }
    with open(RESULTS_PATH, "w") as f:
        json.dump(results, f, indent=2)

    print()
    print(f"Wrote results to {RESULTS_PATH}")
    return results


if __name__ == "__main__":
    run()
