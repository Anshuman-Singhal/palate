"""Taste card builder: fingerprint, archetypes, and top signals."""
from .embed import ATTRIBUTES
from .vocab import DISPLAY_NAMES

# Fingerprint order is fixed by the plan, Section 7.1. Note it differs
# from the attribute order in embed.py.
FINGERPRINT_SPEC = [
    ("intensity", "Intensity", "Gentle", "Gripping"),
    ("warmth", "Warmth", "Cool and distant", "Open hearted"),
    ("complexity", "Complexity", "Direct", "Layered"),
    ("nostalgia", "Nostalgia", "Present tense", "Steeped in the past"),
    ("darkness", "Darkness", "Light seeking", "Dark dwelling"),
    ("playfulness", "Playfulness", "Solemn", "Mischievous"),
    ("intimacy", "Intimacy", "Big canvas", "Close up"),
    ("pace", "Pace", "Unhurried", "Propulsive"),
]

CATEGORY_ORDER = ["movies", "albums", "books", "restaurants"]
CATEGORY_LABEL = {
    "movies": "Movies", "albums": "Albums",
    "books": "Books", "restaurants": "Restaurants",
}

ARCHETYPES = {
    "The Slow Burner": {
        "name": "The Slow Burner",
        "tagline": "You give things time, and they repay it.",
        "description": "You choose works that build gradually and trust you to stay with them. At the table and on the page, you prefer a long arc to a quick effect.",
    },
    "The Dark Cartographer": {
        "name": "The Dark Cartographer",
        "tagline": "You map difficult territory carefully, and you do not look away.",
        "description": "You are drawn to work that sits with loss, dread, and hard choices without flinching. You want that darkness handled with precision, not used for shock.",
    },
    "The Warm Realist": {
        "name": "The Warm Realist",
        "tagline": "You look for tenderness that has been earned, close up.",
        "description": "You favour stories and rooms that feel generous and grounded in ordinary life. Warmth matters to you most when it stays honest about how hard things can be.",
    },
    "The Playful Maximalist": {
        "name": "The Playful Maximalist",
        "tagline": "You like it big, bright, and game for anything.",
        "description": "You reach for work with energy to spare, where invention and appetite lead. A crowded table, a bold chorus, and a plot that keeps swinging all suit you.",
    },
    "The Nostalgic Romantic": {
        "name": "The Nostalgic Romantic",
        "tagline": "You live partly in memory, and you like it there.",
        "description": "You are moved by work that looks backward with longing, to first loves, old rooms, and earlier versions of yourself. The past, in your picks, is a place you revisit on purpose.",
    },
    "The Cerebral Minimalist": {
        "name": "The Cerebral Minimalist",
        "tagline": "You prefer it spare, exact, and idea driven.",
        "description": "You choose work that says a great deal with very little, and trusts structure to carry feeling. Ornament rarely persuades you; precision does.",
    },
    "The Restless Explorer": {
        "name": "The Restless Explorer",
        "tagline": "You move forward quickly, and you rarely order the same thing twice.",
        "description": "Your picks span categories and keep changing direction, with momentum valued over familiarity. Newness, for you, is not a risk to manage but the point itself.",
    },
    "The Tender Observer": {
        "name": "The Tender Observer",
        "tagline": "You notice small things closely, and you remember them.",
        "description": "You are drawn to close, warm work that pays attention to quiet gestures and ordinary days. Scale matters less to you than care does.",
    },
    "The Eclectic": {
        "name": "The Eclectic",
        "tagline": "Your taste spans widely, and no single thread holds it all.",
        "description": "Your picks range across moods, forms, and categories without settling into one pattern. That breadth is the signal: you follow curiosity rather than a house style.",
    },
}


def _clamp(value, lo, hi):
    return max(lo, min(hi, value))


def fingerprint(profile, loved_items=None):
    """Compute the 8 fingerprint scores per plan Section 7.1.

    loved_items is optional. When supplied, the consistency adjustment
    is computed exactly as specified. When omitted, the adjustment is
    zero and the score is the rounded mean, which keeps build_card a
    pure function of the profile for callers without catalog access.
    """
    means = profile["attribute_means"]
    adjustments = {key: 0.0 for key, _, _, _ in FINGERPRINT_SPEC}
    if loved_items:
        for item in loved_items:
            attrs = item["attributes"]
            ranked = sorted(ATTRIBUTES, key=lambda k: (-attrs[k], ATTRIBUTES.index(k)))
            top2 = ranked[:2]
            bottom2 = ranked[-2:]
            for key in top2:
                if attrs[key] >= 0.5:
                    adjustments[key] = adjustments.get(key, 0.0) + 0.05
            for key in bottom2:
                if attrs[key] <= 0.3:
                    adjustments[key] = adjustments.get(key, 0.0) - 0.05
    out = []
    for key, label, low_label, high_label in FINGERPRINT_SPEC:
        adj = _clamp(adjustments.get(key, 0.0), -0.10, 0.10)
        score = round(100 * _clamp(means[key] + adj, 0.0, 1.0))
        out.append({
            "key": key, "label": label, "score": int(score),
            "low_label": low_label, "high_label": high_label,
        })
    return out


def assign_archetype(fp, profile):
    """Assign an archetype by the ordered rules of plan Section 7.2.

    fp may be a fingerprint list from fingerprint() or a dict of scores.
    """
    if isinstance(fp, list):
        scores = {entry["key"]: entry["score"] for entry in fp}
    else:
        scores = dict(fp)
    # Normalise capitalised keys if a caller passes display names.
    norm = {}
    for k, v in scores.items():
        norm[k.lower()] = v
    scores = norm
    pace = scores.get("pace", 0)
    complexity = scores.get("complexity", 0)
    intensity = scores.get("intensity", 0)
    darkness = scores.get("darkness", 0)
    warmth = scores.get("warmth", 0)
    intimacy = scores.get("intimacy", 0)
    playfulness = scores.get("playfulness", 0)
    nostalgia = scores.get("nostalgia", 0)

    counts = profile.get("category_counts", {}) if profile else {}
    n_categories = sum(1 for v in counts.values() if v > 0)

    if pace <= 35 and complexity >= 55 and intensity <= 55:
        return ARCHETYPES["The Slow Burner"]
    if darkness >= 65 and complexity >= 55:
        return ARCHETYPES["The Dark Cartographer"]
    if warmth >= 65 and intimacy >= 55 and darkness <= 55:
        return ARCHETYPES["The Warm Realist"]
    if playfulness >= 60 and intensity >= 55:
        return ARCHETYPES["The Playful Maximalist"]
    if nostalgia >= 60 and warmth >= 50:
        return ARCHETYPES["The Nostalgic Romantic"]
    if complexity >= 60 and playfulness <= 40 and intimacy >= 45:
        return ARCHETYPES["The Cerebral Minimalist"]
    if pace >= 60 and nostalgia <= 45 and n_categories >= 3:
        return ARCHETYPES["The Restless Explorer"]
    if warmth >= 50 and intimacy >= 60:
        return ARCHETYPES["The Tender Observer"]
    return ARCHETYPES["The Eclectic"]


def top_signals(profile):
    """Top signals: 3 themes, 2 tags, 1 category, in that order."""
    theme_aff = profile.get("theme_affinity", {})
    tag_aff = profile.get("tag_affinity", {})
    themes = sorted(theme_aff.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    tags = sorted(tag_aff.items(), key=lambda kv: (-kv[1], kv[0]))[:2]
    signals = []
    for name, score in themes:
        signals.append({"kind": "theme", "label": DISPLAY_NAMES.get(name, name), "score": round(score, 4)})
    for name, score in tags:
        signals.append({"kind": "tag", "label": DISPLAY_NAMES.get(name, name), "score": round(score, 4)})
    counts = profile.get("category_counts", {})
    best_cat = None
    best_count = -1
    for cat in CATEGORY_ORDER:
        c = counts.get(cat, 0)
        if c > best_count:
            best_count = c
            best_cat = cat
    if best_cat is not None:
        signals.append({
            "kind": "category",
            "label": f"Rooted in {best_cat}",
            "score": best_count,
        })
    return signals


def build_card(profile, titles=None, loved_items=None):
    """Build the card dict per plan Section 7.4."""
    fp = fingerprint(profile, loved_items=loved_items)
    archetype = assign_archetype(fp, profile)
    signals = top_signals(profile)
    return {
        "fingerprint": fp,
        "archetype": dict(archetype),
        "signals": signals,
        "pick_summary": {
            "count": profile.get("pick_count", len(profile.get("pick_ids", []))),
            "categories": profile.get("category_counts", {}),
            "titles": list(titles) if titles else [],
        },
    }
