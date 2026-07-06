#!/usr/bin/env python3
"""
Render the data broker map: source -> aggregator -> reseller.
Shows the graph, opt-out difficulty, and a prioritized removal strategy.

Usage: python3 map.py
"""

import json
from pathlib import Path

REGISTRY = Path(__file__).parent / "brokers.json"

LAYER_ORDER = ["source", "aggregator", "reseller"]
LAYER_LABEL = {
    "source": "SOURCES (where data is born)",
    "aggregator": "AGGREGATORS (wholesalers — the root cause of reappearance)",
    "reseller": "RESELLERS (the retail people-search sites you see)",
}


def stars(n):
    return "●" * n + "○" * (5 - n)


def main():
    data = json.loads(REGISTRY.read_text())
    brokers = data["brokers"]

    print("\n" + "=" * 64)
    print("  DATA BROKER MAP  —  trace the source, don't just delete leaves")
    print("=" * 64)

    by_layer = {layer: [b for b in brokers if b["layer"] == layer] for layer in LAYER_ORDER}

    for layer in LAYER_ORDER:
        items = by_layer.get(layer, [])
        if not items:
            continue
        print(f"\n┌─ {LAYER_LABEL[layer]}")
        for b in sorted(items, key=lambda x: x["difficulty"]):
            diff = stars(b["difficulty"])
            print(f"│  {b['name']:<26} opt-out: {b['opt_out_method']:<8} difficulty {diff}")
        print("│")

    # Strategy
    aggregators = by_layer.get("aggregator", [])
    resellers = by_layer.get("reseller", [])
    easy_resellers = sorted([b for b in resellers if b["difficulty"] <= 2],
                            key=lambda x: x["difficulty"])

    print("\n" + "=" * 64)
    print("  REMOVAL STRATEGY  (highest leverage first)")
    print("=" * 64)
    print(f"""
  The mistake everyone makes: deleting only resellers. They reappear in
  weeks because the {len(aggregators)} aggregators above re-feed them.

  Do it in this order:

  1. HIT THE AGGREGATORS FIRST ({len(aggregators)} of them) — this is the root.
     Removing here stops the re-feed that regrows the resellers:
       {', '.join(b['name'] for b in aggregators)}

  2. THEN CLEAR THE EASY RESELLERS ({len(easy_resellers)} quick wins, difficulty <= 2):
       {', '.join(b['name'] for b in easy_resellers)}

  3. THE HARD ONES last (phone / account / mail) — batch them:
       {', '.join(b['name'] for b in resellers if b['difficulty'] >= 3)}

  Total brokers mapped: {len(brokers)}
""")
    print("  Next build step: the canary scanner — seed tagged data, then")
    print("  detect which reseller surfaces which variant to trace the leak.")
    print("=" * 64 + "\n")


if __name__ == "__main__":
    main()
