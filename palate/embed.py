"""Embedding engine for Palate.

Deterministic 80 dimension embedding built from structured attributes.
Blocks: A tags (36, weight 1.0), B themes (24, weight 1.4),
C attributes (8, weight 0.8), D era (6, weight 0.5), E setting (6, weight 0.5).
Every vector is L2 normalized, so cosine is a plain dot product.
"""
import math

TAGS = [
    "slow-burn", "high-concept", "character-driven", "plot-twist",
    "atmospheric", "minimalist", "maximalist", "nostalgic",
    "futuristic", "historical", "intimate", "epic-scale",
    "ensemble", "solo-journey", "nonlinear", "dialogue-heavy",
    "visual-first", "lyrical", "raw", "polished",
    "experimental", "classic-form", "comfort", "challenging",
    "humorous", "melancholic", "hopeful", "bleak",
    "romantic", "political", "philosophical", "personal",
    "communal", "sensory", "cerebral", "handmade",
]

THEMES = [
    "father-son", "mother-daughter", "family-bonds", "grief-and-loss",
    "coming-of-age", "identity", "memory", "time",
    "mortality", "love-and-longing", "friendship", "ambition",
    "power", "freedom", "belonging", "exile",
    "redemption", "survival", "creativity", "faith",
    "technology-and-humanity", "nature", "city-life", "food-as-love",
]

ATTRIBUTES = [
    "intensity", "warmth", "complexity", "darkness",
    "playfulness", "nostalgia", "pace", "intimacy",
]

ERAS = [
    "era-pre70", "era-70s-80s", "era-90s",
    "era-2000s", "era-2010s", "era-2020s",
]

SETTINGS = ["urban", "rural", "coastal", "domestic", "wilderness", "otherworld"]
SETTING_DIMS = [
    "setting-urban", "setting-rural", "setting-coastal",
    "setting-domestic", "setting-wilderness", "setting-otherworld",
]

DIMENSION = 80
# Block start indices
TAG_START = 0
THEME_START = 36
ATTR_START = 60
ERA_START = 68
SETTING_START = 74

BLOCK_WEIGHTS = {"tags": 1.0, "themes": 1.4, "attributes": 0.8, "era": 0.5, "setting": 0.5}

_TAG_INDEX = {t: i for i, t in enumerate(TAGS)}
_THEME_INDEX = {t: i for i, t in enumerate(THEMES)}
_ERA_INDEX = {e: i for i, e in enumerate(ERAS)}
_SETTING_INDEX = {s: i for i, s in enumerate(SETTINGS)}


def embed_item(item):
    """Return the L2 normalized 80 float embedding for a catalog item."""
    raw = [0.0] * DIMENSION
    for tag in item.get("tags", []):
        if tag in _TAG_INDEX:
            raw[TAG_START + _TAG_INDEX[tag]] = 1.0
    for entry in item.get("themes", []):
        name = entry["name"]
        if name in _THEME_INDEX:
            raw[THEME_START + _THEME_INDEX[name]] = float(entry["weight"])
    attrs = item.get("attributes", {})
    for i, key in enumerate(ATTRIBUTES):
        raw[ATTR_START + i] = float(attrs.get(key, 0.0))
    era = item.get("era")
    if era in _ERA_INDEX:
        raw[ERA_START + _ERA_INDEX[era]] = 1.0
    settings = item.get("setting", [])
    for pos, setting in enumerate(settings[:2]):
        if setting in _SETTING_INDEX:
            raw[SETTING_START + _SETTING_INDEX[setting]] = 1.0 if pos == 0 else 0.7
    weighted = [0.0] * DIMENSION
    for i in range(DIMENSION):
        if i < THEME_START:
            w = BLOCK_WEIGHTS["tags"]
        elif i < ATTR_START:
            w = BLOCK_WEIGHTS["themes"]
        elif i < ERA_START:
            w = BLOCK_WEIGHTS["attributes"]
        elif i < SETTING_START:
            w = BLOCK_WEIGHTS["era"]
        else:
            w = BLOCK_WEIGHTS["setting"]
        weighted[i] = raw[i] * w
    norm = math.sqrt(sum(v * v for v in weighted))
    assert norm > 0, "embedding norm must be above zero"
    return [v / norm for v in weighted]


def neutral_prior_raw():
    """Return the unnormalized weighted prior vector described in the plan.

    No tags, no themes, all attributes at 0.5, era and setting blocks zero,
    passed through the same block weights.
    """
    vec = [0.0] * DIMENSION
    for i in range(len(ATTRIBUTES)):
        vec[ATTR_START + i] = 0.5 * BLOCK_WEIGHTS["attributes"]
    return vec


def cosine(a, b):
    """Cosine similarity. Inputs are expected to be unit vectors in
    production, but this function normalizes defensively by the product
    of norms so it is correct for any nonzero vectors."""
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    # For unit vectors this is just the dot product; dividing keeps the
    # function honest when called with unnormalized test vectors.
    if abs(na - 1.0) < 1e-12 and abs(nb - 1.0) < 1e-12:
        return dot
    return dot / (na * nb)
