import unittest

from palate.card import assign_archetype, build_card, ARCHETYPES
from palate.catalog import CatalogStore
from palate.profile import build_profile
from tests.fixtures import F2

ORDER = ["intensity", "warmth", "complexity", "nostalgia",
         "darkness", "playfulness", "intimacy", "pace"]


def fp(**scores):
    base = {"intensity": 50, "warmth": 50, "complexity": 50, "nostalgia": 50,
            "darkness": 50, "playfulness": 50, "intimacy": 50, "pace": 50}
    base.update(scores)
    return base


def profile_stub(categories=None):
    return {"category_counts": categories or {"movies": 2, "albums": 2, "books": 1, "restaurants": 0},
            "theme_affinity": {}, "tag_affinity": {}, "attribute_means": {},
            "pick_count": 5, "pick_ids": []}


class TestCard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = CatalogStore.from_file()

    def test_fingerprint_range_and_order(self):
        profile = build_profile(self.store, F2)
        card = build_card(profile)
        self.assertEqual([e["key"] for e in card["fingerprint"]], ORDER)
        for entry in card["fingerprint"]:
            self.assertIsInstance(entry["score"], int)
            self.assertGreaterEqual(entry["score"], 0)
            self.assertLessEqual(entry["score"], 100)

    def test_archetype_rules(self):
        cases = [
            (fp(pace=35, complexity=55, intensity=55), "The Slow Burner"),
            (fp(darkness=65, complexity=55, pace=50), "The Dark Cartographer"),
            (fp(warmth=65, intimacy=55, darkness=55, pace=50), "The Warm Realist"),
            (fp(playfulness=60, intensity=55, pace=50), "The Playful Maximalist"),
            (fp(nostalgia=60, warmth=50, pace=50), "The Nostalgic Romantic"),
            (fp(complexity=60, playfulness=40, intimacy=45, pace=50, nostalgia=40), "The Cerebral Minimalist"),
            (fp(pace=60, nostalgia=45), "The Restless Explorer"),
            (fp(warmth=50, intimacy=60, pace=50, nostalgia=40), "The Tender Observer"),
            (fp(pace=50, nostalgia=50), "The Eclectic"),
        ]
        for scores, expected in cases:
            result = assign_archetype(scores, profile_stub(
                categories={"movies": 2, "albums": 2, "books": 1, "restaurants": 0}))
            self.assertEqual(result["name"], expected, msg=f"{scores} gave {result['name']}")

    def test_archetype_boundary_slow_burner(self):
        # Pace exactly 35 matches, 36 does not (other conditions held,
        # and no later rule should claim this profile either).
        hit = assign_archetype(fp(pace=35, complexity=55, intensity=55, nostalgia=40), profile_stub())
        self.assertEqual(hit["name"], "The Slow Burner")
        miss = assign_archetype(fp(pace=36, complexity=55, intensity=55, nostalgia=40,
                                   warmth=40, intimacy=40, darkness=40), profile_stub())
        self.assertNotEqual(miss["name"], "The Slow Burner")

    def test_restless_explorer_needs_three_categories(self):
        two_cat = profile_stub(categories={"movies": 5, "albums": 0, "books": 0, "restaurants": 0})
        result = assign_archetype(fp(pace=70, nostalgia=30, warmth=40, intimacy=40), two_cat)
        self.assertNotEqual(result["name"], "The Restless Explorer")

    def test_all_nine_archetypes_have_copy(self):
        self.assertEqual(len(ARCHETYPES), 9)
        for entry in ARCHETYPES.values():
            self.assertTrue(entry["name"])
            self.assertTrue(entry["tagline"])
            self.assertTrue(entry["description"])

    def test_signals_shape(self):
        profile = build_profile(self.store, F2)
        card = build_card(profile)
        kinds = [s["kind"] for s in card["signals"]]
        self.assertEqual(kinds, ["theme", "theme", "theme", "tag", "tag", "category"])

    def test_card_determinism(self):
        profile = build_profile(self.store, F2)
        self.assertEqual(build_card(profile), build_card(profile))


if __name__ == "__main__":
    unittest.main()
