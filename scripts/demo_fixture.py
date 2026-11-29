#!/usr/bin/env python3
"""Run one full fixture profile end to end and print the results.

Uses fixture F1, The Slow Sci-Fi Thinker. Prints the profile summary,
all 12 recommendations with explanations, and the taste card summary.
Run from the project root: python3 scripts/demo_fixture.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from palate.catalog import CatalogStore  # noqa: E402
from palate.profile import build_profile  # noqa: E402
from palate.recommend import recommend  # noqa: E402
from palate.explain import explain  # noqa: E402
from palate.card import build_card  # noqa: E402
from tests.fixtures import F1  # noqa: E402


def main():
    store = CatalogStore.from_file()
    profile = build_profile(store, F1)
    loved = [store.get(pid) for pid in profile["pick_ids"]]
    print("Fixture F1, The Slow Sci-Fi Thinker")
    print("Picks:")
    for item in loved:
        print(f"  - {item['title']} ({item['category']})")
    print()
    recs = recommend(profile, store)
    print(f"Recommendations ({len(recs)}):")
    current = None
    for rec in recs:
        if rec["category"] != current:
            current = rec["category"]
            print(f"\n  {current.upper()}")
        exp = explain(rec, profile, loved)
        kind = " (deeper cut)" if rec["kind"] == "stretch" else ""
        print(f"  * {rec['item']['title']} by {rec['item']['creator']} "
              f"[score {rec['score']}] {kind}")
        print(f"    {exp['text']}")
    print()
    card = build_card(profile, titles=[it["title"] for it in loved], loved_items=loved)
    print("Taste card summary:")
    print(f"  Archetype: {card['archetype']['name']}")
    print(f"  Tagline: {card['archetype']['tagline']}")
    print("  Fingerprint: " + ", ".join(
        f"{e['label']} {e['score']}" for e in card["fingerprint"]))
    print("  Top signals: " + ", ".join(
        f"{s['label']} ({s['kind']})" for s in card["signals"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
