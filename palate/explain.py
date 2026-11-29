"""Explanation generator: ranked reasons and sentence templates.

Every phrase in a generated sentence traces to a shared theme, a shared
tag, a close distinctive attribute, or a loved item title. The optional
LLM polish hook lives here only, behind PALATE_ENABLE_LLM_POLISH.
"""
import os

from .embed import ATTRIBUTES, embed_item, cosine
from .vocab import DISPLAY_NAMES, ATTRIBUTE_PHRASES


def extract_reasons(candidate, profile, loved_items):
    """Compute the four ranked reason lists of plan Section 6.2."""
    theme_aff = profile.get("theme_affinity", {})
    tag_aff = profile.get("tag_affinity", {})
    cand_theme_weight = {t["name"]: t["weight"] for t in candidate["themes"]}

    shared_themes = []
    for name, weight in cand_theme_weight.items():
        if theme_aff.get(name, 0) > 0:
            shared_themes.append({
                "name": name, "affinity": theme_aff[name],
                "weight_in_candidate": weight,
                "rank": theme_aff[name] * weight,
            })
    shared_themes.sort(key=lambda e: (-e["rank"], e["name"]))
    shared_themes = shared_themes[:3]

    shared_tags = []
    for tag in candidate["tags"]:
        if tag_aff.get(tag, 0) > 0:
            shared_tags.append({"name": tag, "affinity": tag_aff[tag]})
    shared_tags.sort(key=lambda e: (-e["affinity"], e["name"]))
    shared_tags = shared_tags[:3]

    means = profile.get("attribute_means", {})
    close_attrs = []
    for idx, key in enumerate(ATTRIBUTES):
        if key not in means:
            continue
        mean = means[key]
        if mean <= 0.35 or mean >= 0.65:
            diff = abs(candidate["attributes"][key] - mean)
            if diff <= 0.2:
                close_attrs.append({"key": key, "diff": diff, "order": idx, "mean": mean})
    close_attrs.sort(key=lambda e: (e["diff"], e["order"]))
    close_attrs = close_attrs[:2]

    # Anchors
    anchors = []
    cand_vec = embed_item(candidate)
    scored = []
    for pos, item in enumerate(loved_items):
        scored.append((item, cosine(cand_vec, embed_item(item)), pos))
    chosen = []
    if shared_themes:
        top_theme = shared_themes[0]["name"]
        chosen = [s for s in scored if any(t["name"] == top_theme for t in s[0]["themes"])]
    if not chosen and shared_tags:
        top_tag = shared_tags[0]["name"]
        chosen = [s for s in scored if top_tag in s[0]["tags"]]
    if not chosen:
        chosen = scored
    chosen.sort(key=lambda s: (-s[1], s[2]))
    anchors = [s[0] for s in chosen[:2]]

    return {
        "themes": shared_themes,
        "tags": shared_tags,
        "attributes": close_attrs,
        "anchors": anchors,
        "_anchor_scores": chosen[:2],
    }


def _attribute_clause(close_attrs):
    if not close_attrs:
        return ""
    top = close_attrs[0]
    key = top["key"]
    direction = "high" if top["mean"] >= 0.5 else "low"
    phrase = ATTRIBUTE_PHRASES[(key, direction)]
    if key == "pace":
        return f"It also matches your pace: {phrase}."
    return f"It also matches your register: {phrase}."


def _lower_first(text):
    if not text:
        return text
    return text[0].lower() + text[1:]


def polish(text, reasons):
    """Optional LLM polish hook. Off by default; a guarded no-op stub.

    When PALATE_ENABLE_LLM_POLISH is not "1", returns the input unchanged.
    When enabled but no key is set, also returns the input unchanged.
    A real provider call may be added behind this function using only
    urllib.request; it must keep the guard in explain() intact.
    """
    if os.environ.get("PALATE_ENABLE_LLM_POLISH", "0") != "1":
        return text
    if not os.environ.get("PALATE_LLM_API_KEY"):
        return text
    # No provider call is wired in the flagship build. Returning the
    # template text is the documented safe fallback.
    return text


def _polish_guard(original, polished, candidate, loved_items):
    """Guard: polished text must keep every title in the original and
    must not drop any theme or tag display phrase from the original."""
    if not polished or not polished.strip():
        return False
    titles = [candidate["title"]] + [it["title"] for it in loved_items]
    for title in titles:
        if title in original and title not in polished:
            return False
    for phrase in DISPLAY_NAMES.values():
        if phrase in original.lower() and phrase not in polished.lower():
            # Only enforce phrases that were load bearing (present in
            # the original as a standalone reason). A strict check here
            # is intentional: any loss falls back to the template.
            return False
    return True


def explain(rec, profile, loved_items):
    """Build the explanation dict for one recommendation.

    rec may be a recommend dict with an "item" key, or a bare item.
    """
    candidate = rec["item"] if isinstance(rec, dict) and "item" in rec else rec
    kind = rec.get("kind", "safe") if isinstance(rec, dict) else "safe"
    reasons = extract_reasons(candidate, profile, loved_items)
    shared_themes = reasons["themes"]
    shared_tags = reasons["tags"]
    close_attrs = reasons["attributes"]
    anchors = reasons["anchors"]
    anchor_title = anchors[0]["title"] if anchors else ""
    cand_title = candidate["title"]

    weak = False
    main = None
    if shared_themes:
        top_theme = shared_themes[0]
        theme_phrase = DISPLAY_NAMES[top_theme["name"]]
        cand_primary = next((t["name"] for t in candidate["themes"] if t["weight"] == 1.0), None)
        anchor_primary = False
        if anchors:
            anchor_primary = any(
                t["name"] == top_theme["name"] and t["weight"] == 1.0
                for t in anchors[0]["themes"]
            )
        if top_theme["weight_in_candidate"] == 1.0 and cand_primary == top_theme["name"] and anchor_primary:
            # T1
            main = (f"Because you love {anchor_title} and its take on {theme_phrase}, "
                    f"this pick follows the same thread: {theme_phrase} at its center.")
        else:
            # T2
            if shared_tags:
                tag_phrase = DISPLAY_NAMES[shared_tags[0]["name"]]
            elif candidate["tags"]:
                tag_phrase = DISPLAY_NAMES[candidate["tags"][0]]
            else:
                tag_phrase = theme_phrase
            main = (f"Your picks keep returning to {theme_phrase} (think of {anchor_title}). "
                    f"{cand_title} lives there too, by way of {tag_phrase}.")
    elif len(shared_tags) >= 2:
        # T3
        first = DISPLAY_NAMES[shared_tags[0]["name"]]
        second = DISPLAY_NAMES[shared_tags[1]["name"]]
        main = (f"You reach for {first} work like {anchor_title}. "
                f"{cand_title} has that same quality, plus {second}.")
    elif len(shared_tags) == 1 and anchors:
        # Weak path using T3 with the single shared tag, flagged as weak
        # only when there is also no close attribute.
        first = DISPLAY_NAMES[shared_tags[0]["name"]]
        if close_attrs:
            main = (f"You reach for {first} work like {anchor_title}. "
                    f"{cand_title} has that same quality, plus {DISPLAY_NAMES[candidate['themes'][0]['name']]}.")
        else:
            weak = True
            main = (f"You reach for {first} work like {anchor_title}. "
                    f"{cand_title} has that same quality, plus {DISPLAY_NAMES[candidate['themes'][0]['name']]}.")
    else:
        weak = True
        category = candidate["category"]
        main = (f"This is the closest match in {category} to the overall shape of "
                f"your profile, even though it shares no single theme with your picks.")

    clause = _attribute_clause(close_attrs)
    if weak and not shared_themes and not shared_tags and not close_attrs:
        clause = ""

    if kind == "stretch" and not weak:
        text = "A deeper cut in the same direction: " + _lower_first(main)
        if clause:
            text = text + " " + clause
    elif kind == "stretch" and weak:
        # Stretch framing is defined for non-weak picks; keep weak text plain.
        text = main + (" " + clause if clause else "")
    else:
        text = main + (" " + clause if clause else "")

    # Optional polish with guard and fallback
    if os.environ.get("PALATE_ENABLE_LLM_POLISH", "0") == "1":
        try:
            polished = polish(text, reasons)
            if polished != text and _polish_guard(text, polished, candidate, anchors):
                text = polished
        except Exception:
            pass

    out_reasons = {
        "themes": [t["name"] for t in shared_themes],
        "tags": [t["name"] for t in shared_tags],
        "attributes": [a["key"] for a in close_attrs],
        "anchors": [a["id"] for a in anchors],
    }
    result = {"text": text, "reasons": out_reasons, "weak": weak}
    return result
