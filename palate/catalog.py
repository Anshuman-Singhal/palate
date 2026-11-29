"""Catalog store: loading, validation, lookup, and search."""
import json
import os
import re

from .embed import TAGS, THEMES, ATTRIBUTES, ERAS, SETTINGS

CATEGORIES = ["movies", "albums", "books", "restaurants"]
PREFIX = {"movies": "mov", "albums": "alb", "books": "bok", "restaurants": "res"}
EXPECTED_COUNTS = {"movies": 36, "albums": 32, "books": 32, "restaurants": 28}
HYPE_WORDS = {"amazing", "perfect", "ultimate", "iconic"}
_ID_RE = re.compile(r"^(mov|alb|bok|res)-[a-z0-9-]+$")


class CatalogError(Exception):
    """Raised when catalog data fails validation."""


def _fail(item_id, field, message):
    raise CatalogError(f"item {item_id}: field {field}: {message}")


def validate_item(item):
    """Validate one item against the schema rules of the plan, Section 3.2."""
    iid = item.get("id", "<missing id>")
    if not isinstance(iid, str) or not _ID_RE.match(iid):
        _fail(iid, "id", "id must match prefix plus lowercase slug")
    category = item.get("category")
    if category not in CATEGORIES:
        _fail(iid, "category", f"unknown category {category!r}")
    if not iid.startswith(PREFIX[category] + "-"):
        _fail(iid, "id", "id prefix does not match category")
    if not isinstance(item.get("title"), str) or not item["title"].strip():
        _fail(iid, "title", "title must be a non-empty string")
    if not isinstance(item.get("creator"), str) or not item["creator"].strip():
        _fail(iid, "creator", "creator must be a non-empty string")
    year = item.get("year")
    if year is not None:
        if not isinstance(year, int) or not (1900 <= year <= 2026):
            _fail(iid, "year", "year must be an integer from 1900 to 2026 or null")
    desc = item.get("description")
    if not isinstance(desc, str):
        _fail(iid, "description", "description must be a string")
    words = desc.split()
    if not (20 <= len(words) <= 45):
        _fail(iid, "description", f"description must be 20 to 45 words, got {len(words)}")
    lowered = {w.strip(".,;:!?\"'()").lower() for w in words}
    bad = lowered & HYPE_WORDS
    if bad:
        _fail(iid, "description", f"description contains hype word {sorted(bad)[0]}")
    tags = item.get("tags")
    if not isinstance(tags, list) or not (3 <= len(tags) <= 5):
        _fail(iid, "tags", "tags must be a list of 3 to 5 entries")
    if len(set(tags)) != len(tags):
        _fail(iid, "tags", "tags must not contain duplicates")
    for tag in tags:
        if tag not in TAGS:
            _fail(iid, "tags", f"unknown tag {tag!r}")
    themes = item.get("themes")
    if not isinstance(themes, list) or not (1 <= len(themes) <= 3):
        _fail(iid, "themes", "themes must be a list of 1 to 3 entries")
    primaries = 0
    seen_themes = set()
    for entry in themes:
        if not isinstance(entry, dict) or set(entry.keys()) != {"name", "weight"}:
            _fail(iid, "themes", "each theme must have exactly name and weight")
        if entry["name"] not in THEMES:
            _fail(iid, "themes", f"unknown theme {entry['name']!r}")
        if entry["name"] in seen_themes:
            _fail(iid, "themes", "duplicate theme")
        seen_themes.add(entry["name"])
        if entry["weight"] == 1.0:
            primaries += 1
        elif entry["weight"] != 0.6:
            _fail(iid, "themes", "theme weight must be 1.0 or 0.6")
    if primaries != 1:
        _fail(iid, "themes", "exactly one theme must have weight 1.0")
    attrs = item.get("attributes")
    if not isinstance(attrs, dict) or set(attrs.keys()) != set(ATTRIBUTES):
        _fail(iid, "attributes", "attributes must have exactly the 8 specified keys")
    for key, value in attrs.items():
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            _fail(iid, "attributes", f"attribute {key} must be a number")
        if not (0.0 <= float(value) <= 1.0):
            _fail(iid, "attributes", f"attribute {key} out of range 0.0 to 1.0")
        if abs(float(value) * 10 - round(float(value) * 10)) > 1e-9:
            _fail(iid, "attributes", f"attribute {key} must be in steps of 0.1")
    if item.get("era") not in ERAS:
        _fail(iid, "era", f"unknown era {item.get('era')!r}")
    setting = item.get("setting")
    if not isinstance(setting, list) or not (1 <= len(setting) <= 2):
        _fail(iid, "setting", "setting must be a list of 1 to 2 entries")
    for s in setting:
        if s not in SETTINGS:
            _fail(iid, "setting", f"unknown setting {s!r}")
    pop = item.get("popularity")
    if not isinstance(pop, (int, float)) or isinstance(pop, bool) or not (0.0 <= float(pop) <= 1.0):
        _fail(iid, "popularity", "popularity must be a number from 0.0 to 1.0")
    if abs(float(pop) * 10 - round(float(pop) * 10)) > 1e-9:
        _fail(iid, "popularity", "popularity must be in steps of 0.1")
    expected_fields = {"id", "title", "creator", "year", "category", "description",
                       "tags", "themes", "attributes", "era", "setting", "popularity"}
    if set(item.keys()) != expected_fields:
        _fail(iid, "fields", f"item must have exactly the schema fields, got {sorted(item.keys())}")


def validate_catalog(items):
    """Validate the whole catalog, including uniqueness of ids."""
    seen = set()
    for item in items:
        validate_item(item)
        if item["id"] in seen:
            _fail(item["id"], "id", "duplicate id")
        seen.add(item["id"])
    return True


def coverage_errors(items):
    """Return a list of coverage rule failures (C1 to C7). C8 is schema."""
    errors = []
    # C1 counts
    counts = {c: 0 for c in CATEGORIES}
    for it in items:
        counts[it["category"]] += 1
    for cat, expected in EXPECTED_COUNTS.items():
        if counts[cat] != expected:
            errors.append(f"C1: category {cat} has {counts[cat]} items, expected {expected}")
    # C2 tags
    for tag in TAGS:
        users = [it for it in items if tag in it["tags"]]
        if len(users) < 3:
            errors.append(f"C2: tag {tag} used by {len(users)} items, need at least 3")
        cats = {it["category"] for it in users}
        if len(cats) < 2:
            errors.append(f"C2: tag {tag} appears in {len(cats)} categories, need at least 2")
    # C3 themes
    for theme in THEMES:
        n = sum(1 for it in items if any(t["name"] == theme for t in it["themes"]))
        if n < 3:
            errors.append(f"C3: theme {theme} used by {n} items, need at least 3")
    # C4 era and setting
    for era in ERAS:
        n = sum(1 for it in items if it["era"] == era)
        if n < 8:
            errors.append(f"C4: era {era} appears on {n} items, need at least 8")
    for setting in SETTINGS:
        n = sum(1 for it in items if setting in it["setting"])
        if n < 8:
            errors.append(f"C4: setting {setting} appears on {n} items, need at least 8")
    # C5 attribute extremes
    for key in ATTRIBUTES:
        low = sum(1 for it in items if it["attributes"][key] <= 0.3)
        high = sum(1 for it in items if it["attributes"][key] >= 0.7)
        if low < 10:
            errors.append(f"C5: attribute {key} has {low} items at 0.3 or below, need at least 10")
        if high < 10:
            errors.append(f"C5: attribute {key} has {high} items at 0.7 or above, need at least 10")
    # C6 popularity per category
    for cat in CATEGORIES:
        pool = [it for it in items if it["category"] == cat]
        deep = sum(1 for it in pool if it["popularity"] <= 0.4)
        canon = sum(1 for it in pool if it["popularity"] >= 0.8)
        if deep < 6:
            errors.append(f"C6: category {cat} has {deep} items at popularity 0.4 or below, need at least 6")
        if canon < 6:
            errors.append(f"C6: category {cat} has {canon} items at popularity 0.8 or above, need at least 6")
    # C7 unique theme sets per category
    for cat in CATEGORIES:
        seen = {}
        for it in [x for x in items if x["category"] == cat]:
            key = frozenset(t["name"] for t in it["themes"])
            if key in seen:
                errors.append(f"C7: items {seen[key]} and {it['id']} in {cat} share the same theme set")
            seen[key] = it["id"]
    return errors


class CatalogStore:
    """In memory catalog with precomputed embeddings."""

    def __init__(self, items):
        validate_catalog(items)
        self._items = list(items)
        self._by_id = {it["id"]: it for it in self._items}
        from .embed import embed_item
        self._vectors = {it["id"]: embed_item(it) for it in self._items}

    @classmethod
    def from_file(cls, path=None):
        if path is None:
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            path = os.path.join(root, "data", "catalog.json")
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return cls(data["items"])

    def get(self, item_id):
        return self._by_id.get(item_id)

    def vector(self, item_id):
        return self._vectors[item_id]

    def all_items(self):
        return list(self._items)

    def by_category(self, category):
        return [it for it in self._items if it["category"] == category]

    def search(self, query=None, category=None):
        items = self._items
        if category is not None:
            items = [it for it in items if it["category"] == category]
        if query:
            q = query.lower()
            items = [it for it in items
                     if q in it["title"].lower() or q in it["creator"].lower()
                     or q in it["description"].lower()]
        order = {c: i for i, c in enumerate(CATEGORIES)}
        return sorted(items, key=lambda it: (order[it["category"]], it["title"]))
