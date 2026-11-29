#!/usr/bin/env python3
"""Validate data/catalog.json against schema (C8) and coverage rules C1 to C7.

Prints one line per failure and exits nonzero on any failure.
Run from the project root: python3 scripts/validate_catalog.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from palate.catalog import CatalogError, coverage_errors, validate_catalog  # noqa: E402
import json  # noqa: E402


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(root, "data", "catalog.json")
    with open(path, "r", encoding="utf-8") as fh:
        items = json.load(fh)["items"]
    failures = []
    try:
        validate_catalog(items)
    except CatalogError as exc:
        failures.append(f"C8: {exc}")
    failures.extend(coverage_errors(items))
    if failures:
        for line in failures:
            print(f"FAIL {line}")
        print(f"{len(failures)} validation failure(s) across {len(items)} items")
        return 1
    print(f"Catalog valid: {len(items)} items, all rules C1 to C8 pass")
    from collections import Counter
    counts = Counter(it["category"] for it in items)
    for cat in ["movies", "albums", "books", "restaurants"]:
        print(f"  {cat}: {counts[cat]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
