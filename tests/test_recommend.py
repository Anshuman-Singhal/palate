import unittest

from palate.catalog import CatalogStore, CATEGORIES
from palate.embed import embed_item, cosine
from palate.profile import build_profile
from palate.recommend import recommend
from palate.explain import explain
from palate.vocab import DISPLAY_NAMES
from palate.card import build_card, fingerprint
from tests.fixtures import FIXTURES, F1, F2, F3, F4


def run_fixture(store, picks):
    profile = build_profile(store, picks)
    loved = [store.get(p) for p in profile["pick_ids"]]
    recs = recommend(profile, store)
    for rec in recs:
        rec["explanation"] = explain(rec, profile, loved)
    return profile, loved, recs


class TestRecommend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = CatalogStore.from_file()
        cls.results = {name: run_fixture(cls.store, picks) for name, picks in FIXTURES.items()}

    def test_no_loved_items_recommended(self):
        for name, (profile, _loved, recs) in self.results.items():
            for rec in recs:
                self.assertNotIn(rec["item"]["id"], profile["pick_ids"], msg=name)

    def test_counts_per_category(self):
        for name, (_p, _l, recs) in self.results.items():
            for cat in CATEGORIES:
                n = len([r for r in recs if r["category"] == cat])
                self.assertEqual(n, 3, msg=f"{name} {cat} has {n}")

    def test_diversity_constraint(self):
        for name, (profile, _l, recs) in self.results.items():
            for cat in CATEGORIES:
                group = [r for r in recs if r["category"] == cat]
                vecs = {r["item"]["id"]: embed_item(r["item"]) for r in group}
                ids = list(vecs.keys())
                for i in range(len(ids)):
                    for j in range(i + 1, len(ids)):
                        sim = cosine(vecs[ids[i]], vecs[ids[j]])
                        if sim > 0.92:
                            # Allowed only if fewer than 3 candidates in
                            # the category existed below the threshold.
                            pool = [it for it in self.store.by_category(cat)
                                    if it["id"] not in profile["pick_ids"]]
                            below = 0
                            for cand in pool:
                                cv = embed_item(cand)
                                if all(cosine(cv, embed_item(o)) <= 0.92
                                       for o in group if o["id"] != cand["id"]):
                                    below += 1
                            self.assertLess(below, 3,
                                            msg=f"{name} {cat} pair {ids[i]} {ids[j]} sim {sim:.3f}")

    def test_stretch_slot(self):
        for name, (_p, _l, recs) in self.results.items():
            for cat in CATEGORIES:
                group = [r for r in recs if r["category"] == cat]
                self.assertEqual(group[-1]["kind"], "stretch", msg=f"{name} {cat}")
                self.assertEqual(sum(1 for r in group if r["kind"] == "stretch"), 1, msg=f"{name} {cat}")

    def test_determinism(self):
        for name, picks in FIXTURES.items():
            _p1, _l1, recs1 = run_fixture(self.store, picks)
            _p2, _l2, recs2 = run_fixture(self.store, picks)
            self.assertEqual([r["item"]["id"] for r in recs1],
                             [r["item"]["id"] for r in recs2], msg=name)

    def test_explanations_reference_only_real_attributes(self):
        for name, (profile, loved, recs) in self.results.items():
            loved_by_id = {it["id"]: it for it in loved}
            for rec in recs:
                exp = rec["explanation"]
                cand = rec["item"]
                cand_themes = {t["name"] for t in cand["themes"]}
                for theme in exp["reasons"]["themes"]:
                    self.assertIn(theme, cand_themes, msg=f"{name} {cand['id']}")
                    self.assertGreater(profile["theme_affinity"].get(theme, 0), 0)
                for tag in exp["reasons"]["tags"]:
                    self.assertIn(tag, cand["tags"], msg=f"{name} {cand['id']}")
                    self.assertGreater(profile["tag_affinity"].get(tag, 0), 0)
                for anchor_id in exp["reasons"]["anchors"]:
                    self.assertIn(anchor_id, profile["pick_ids"], msg=f"{name} {cand['id']}")
                # Text contains at least one anchor title exactly as stored
                self.assertTrue(
                    any(loved_by_id[a]["title"] in exp["text"] for a in exp["reasons"]["anchors"]),
                    msg=f"{name} {cand['id']}: {exp['text']}")
                # Text contains the display phrase of the top reason
                if exp["reasons"]["themes"]:
                    phrase = DISPLAY_NAMES[exp["reasons"]["themes"][0]]
                    self.assertIn(phrase, exp["text"], msg=f"{name} {cand['id']}: {exp['text']}")
                elif exp["reasons"]["tags"]:
                    phrase = DISPLAY_NAMES[exp["reasons"]["tags"][0]]
                    self.assertIn(phrase, exp["text"], msg=f"{name} {cand['id']}: {exp['text']}")

    def test_no_weak_explanations_in_fixtures(self):
        for name, (_p, _l, recs) in self.results.items():
            for rec in recs:
                self.assertFalse(rec["explanation"].get("weak"),
                                 msg=f"{name} {rec['item']['id']}: {rec['explanation']['text']}")

    # Fixture specific properties, plan Section 11.5

    def test_f1_slow_scifi_thinker(self):
        profile, loved, recs = self.results["F1"]
        top_theme = sorted(profile["theme_affinity"].items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        self.assertIn(top_theme, {"time", "memory", "father-son"})
        card = build_card(profile, loved_items=loved)
        scores = {e["key"]: e["score"] for e in card["fingerprint"]}
        self.assertLessEqual(scores["pace"], 40)
        self.assertGreaterEqual(scores["complexity"], 55)
        self.assertIn(card["archetype"]["name"], {"The Slow Burner", "The Cerebral Minimalist"})
        movie_recs = [r for r in recs if r["category"] == "movies"]
        shared = [r for r in movie_recs if r["explanation"]["reasons"]["themes"]]
        self.assertGreaterEqual(len(shared), 2)
        for rec in recs:
            self.assertLess(rec["item"]["attributes"]["pace"], 0.8)

    def test_f2_warm_comfort_seeker(self):
        profile, loved, recs = self.results["F2"]
        card = build_card(profile, loved_items=loved)
        scores = {e["key"]: e["score"] for e in card["fingerprint"]}
        self.assertGreaterEqual(scores["warmth"], 60)
        self.assertLessEqual(scores["darkness"], 40)
        rest = [r for r in recs if r["category"] == "restaurants"]
        self.assertTrue(any(
            "food-as-love" in {t["name"] for t in r["item"]["themes"]} or "comfort" in r["item"]["tags"]
            for r in rest))
        for rec in recs:
            if rec["kind"] == "safe":
                self.assertLess(rec["item"]["attributes"]["darkness"], 0.7)

    def test_f3_dark_intense(self):
        profile, loved, recs = self.results["F3"]
        card = build_card(profile, loved_items=loved)
        scores = {e["key"]: e["score"] for e in card["fingerprint"]}
        self.assertGreaterEqual(scores["darkness"], 60)
        self.assertIn(card["archetype"]["name"], {"The Dark Cartographer", "The Slow Burner"})
        dark = [r for r in recs if r["item"]["attributes"]["darkness"] >= 0.5]
        self.assertGreaterEqual(len(dark), len(recs) // 2)
        for rec in recs:
            if rec["kind"] == "safe":
                self.assertNotIn("comfort", rec["item"]["tags"])

    def test_f4_playful_nostalgic(self):
        profile, loved, recs = self.results["F4"]
        card = build_card(profile, loved_items=loved)
        scores = {e["key"]: e["score"] for e in card["fingerprint"]}
        self.assertGreaterEqual(scores["playfulness"], 55)
        self.assertGreaterEqual(scores["nostalgia"], 55)
        labels = [s["label"] for s in card["signals"]]
        kinds = [(s["kind"], s["label"]) for s in card["signals"]]
        hit = any(
            (k == "theme" and lab in {DISPLAY_NAMES["memory"], DISPLAY_NAMES["coming-of-age"]})
            or (k == "tag" and lab == DISPLAY_NAMES["nostalgic"])
            for k, lab in kinds)
        self.assertTrue(hit, msg=f"signals: {labels}")
        stretches = [r for r in recs if r["kind"] == "stretch"]
        self.assertEqual(len(stretches), 4)
        deep = [r for r in stretches if r["item"]["popularity"] <= 0.4]
        self.assertGreaterEqual(len(deep), 2)


if __name__ == "__main__":
    unittest.main()
