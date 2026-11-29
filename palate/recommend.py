"""Recommender: cosine scoring, MMR diversity, safe and stretch slots."""
from .catalog import CATEGORIES
from .embed import embed_item, cosine


def _vectors_for(catalog, items):
    if hasattr(catalog, "vector"):
        return {it["id"]: catalog.vector(it["id"]) for it in items}
    return {it["id"]: embed_item(it) for it in items}


def _all_items(catalog):
    if hasattr(catalog, "all_items"):
        return catalog.all_items()
    if isinstance(catalog, dict):
        return list(catalog.values())
    return list(catalog)


def _mmr_pick(candidates, profile_vec, vectors, selected_vecs, stretch=False):
    """Pick one candidate by MMR. Returns (item, base_score) or None."""
    best = None
    best_key = None
    for item in candidates:
        vec = vectors[item["id"]]
        base = cosine(profile_vec, vec)
        if selected_vecs:
            redundancy = max(cosine(vec, sv) for sv in selected_vecs)
        else:
            redundancy = 0.0
        mmr = 0.75 * base - 0.25 * redundancy
        score = mmr + 0.08 * (1.0 - item["popularity"]) if stretch else mmr
        # Sort key: highest score, then highest base, then id ascending.
        key = (score, base)
        if best is None or key > best_key or (key == best_key and item["id"] < best["id"]):
            best = item
            best_key = key
            best_base = base
    if best is None:
        return None
    return best, best_base


def recommend(profile, catalog, per_category=3):
    """Return a flat list of recommendation dicts grouped by category.

    Each entry: item, score (base cosine rounded to 4 places), kind,
    category. Explanations are added by the caller via explain.py.
    """
    all_items = _all_items(catalog)
    vectors = _vectors_for(catalog, all_items)
    profile_vec = profile["vector"]
    loved = set(profile["pick_ids"])
    results = []
    for category in CATEGORIES:
        pool = [it for it in all_items if it["category"] == category and it["id"] not in loved]
        if not pool or per_category <= 0:
            continue
        selected = []
        selected_vecs = []
        safe_pool = [it for it in pool if it["popularity"] >= 0.5]
        n_safe = min(2, per_category - 1) if per_category >= 2 else per_category
        # Safe slots
        for _ in range(n_safe):
            source_pool = [it for it in safe_pool if it not in selected]
            if not source_pool:
                source_pool = [it for it in pool if it not in selected]
            if not source_pool:
                break
            picked = _mmr_pick(source_pool, profile_vec, vectors, selected_vecs, stretch=False)
            if picked is None:
                break
            item, base = picked
            selected.append(item)
            selected_vecs.append(vectors[item["id"]])
            results.append({"item": item, "score": round(base, 4), "kind": "safe", "category": category})
        # Stretch slot (and any remaining slots)
        while len([r for r in results if r["category"] == category]) < per_category:
            remaining = [it for it in pool if it not in selected]
            if not remaining:
                break
            is_last = len([r for r in results if r["category"] == category]) == per_category - 1
            picked = _mmr_pick(remaining, profile_vec, vectors, selected_vecs, stretch=True)
            if picked is None:
                break
            item, base = picked
            selected.append(item)
            selected_vecs.append(vectors[item["id"]])
            kind = "stretch" if is_last else "safe"
            results.append({"item": item, "score": round(base, 4), "kind": kind, "category": category})
    return results


def group_recommendations(recs):
    """Group a flat rec list into the API shape, in fixed category order."""
    groups = []
    for category in CATEGORIES:
        picks = [r for r in recs if r["category"] == category]
        groups.append({"category": category, "picks": picks})
    return groups
