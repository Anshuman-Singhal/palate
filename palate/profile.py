"""Taste profiler: weighted centroid with category balancing and shrinkage."""
import math

from .embed import ATTRIBUTES, embed_item, neutral_prior_raw

MIN_PICKS = 5
MAX_PICKS = 15


class ProfileError(ValueError):
    """Value error carrying a machine readable code."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def dedupe(ids):
    seen = set()
    out = []
    for i in ids:
        if i not in seen:
            seen.add(i)
            out.append(i)
    return out


def _resolve_items(source, pick_ids):
    """Resolve picked items from several accepted source shapes.

    Supported: (store_or_mapping_or_list, pick_ids) or (list_of_items, None).
    """
    if pick_ids is None:
        # source is a list of item dicts already picked, in order
        return list(source), [it["id"] for it in source], None
    ids = dedupe(list(pick_ids))
    if hasattr(source, "get") and hasattr(source, "vector"):
        # CatalogStore
        items = []
        for pid in ids:
            item = source.get(pid)
            if item is None:
                raise ProfileError("unknown_item", f"unknown item id: {pid}")
            items.append(item)
        return items, ids, source
    if isinstance(source, dict):
        items = []
        for pid in ids:
            if pid not in source:
                raise ProfileError("unknown_item", f"unknown item id: {pid}")
            items.append(source[pid])
        return items, ids, None
    # list of all items
    by_id = {it["id"]: it for it in source}
    items = []
    for pid in ids:
        if pid not in by_id:
            raise ProfileError("unknown_item", f"unknown item id: {pid}")
        items.append(by_id[pid])
    return items, ids, None


def build_profile(source, pick_ids=None):
    """Build a profile dict per plan Section 4.

    Call as build_profile(catalog_store, pick_ids),
    build_profile(all_items_list, pick_ids), or build_profile(picked_items).
    """
    items, ids, store = _resolve_items(source, pick_ids)
    n = len(ids)
    if n < MIN_PICKS:
        raise ProfileError("too_few_picks", f"need at least {MIN_PICKS} picks, got {n}")
    if n > MAX_PICKS:
        raise ProfileError("too_many_picks", f"at most {MAX_PICKS} picks allowed, got {n}")

    # Category counts and balancing weights
    category_counts = {"movies": 0, "albums": 0, "books": 0, "restaurants": 0}
    for it in items:
        category_counts[it["category"]] += 1
    cat_w = []
    for it in items:
        cat_w.append(1.0 / math.sqrt(category_counts[it["category"]]))

    # Vectors
    if store is not None:
        vectors = [store.vector(it["id"]) for it in items]
    else:
        vectors = [embed_item(it) for it in items]

    total_w = sum(cat_w)
    raw = [0.0] * 80
    for w, vec in zip(cat_w, vectors):
        for d in range(80):
            raw[d] += w * vec[d]
    raw = [v / total_w for v in raw]

    # Shrinkage toward the neutral prior
    alpha = n / (n + 3)
    prior = neutral_prior_raw()
    norm_raw = math.sqrt(sum(v * v for v in raw))
    norm_prior = math.sqrt(sum(v * v for v in prior))
    if norm_prior > 0 and norm_raw > 0:
        scale = norm_raw / norm_prior
        prior_dir = [v * scale for v in prior]
    else:
        prior_dir = prior
    blended = [alpha * raw[d] + (1 - alpha) * prior_dir[d] for d in range(80)]
    norm_b = math.sqrt(sum(v * v for v in blended))
    vector = [v / norm_b for v in blended] if norm_b > 0 else blended

    # Tag and theme affinity
    tag_affinity = {}
    for w, it in zip(cat_w, items):
        for tag in it["tags"]:
            tag_affinity[tag] = tag_affinity.get(tag, 0.0) + w
    tag_affinity = {k: v for k, v in tag_affinity.items() if v > 0}
    theme_affinity = {}
    for w, it in zip(cat_w, items):
        for entry in it["themes"]:
            theme_affinity[entry["name"]] = theme_affinity.get(entry["name"], 0.0) + w * entry["weight"]
    theme_affinity = {k: v for k, v in theme_affinity.items() if v > 0}

    # Attribute means
    attribute_means = {}
    for key in ATTRIBUTES:
        attribute_means[key] = sum(w * it["attributes"][key] for w, it in zip(cat_w, items)) / total_w

    return {
        "pick_ids": ids,
        "vector": vector,
        "tag_affinity": tag_affinity,
        "theme_affinity": theme_affinity,
        "attribute_means": attribute_means,
        "category_counts": category_counts,
        "pick_count": n,
    }
