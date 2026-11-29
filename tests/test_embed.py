import math
import unittest

from palate.embed import embed_item, cosine, TAGS, THEMES, TAG_START, THEME_START, ERA_START
from palate.catalog import CatalogError, validate_item


def fixture_item(**overrides):
    item = {
        "id": "mov-fixture",
        "title": "Fixture",
        "creator": "Someone",
        "year": 2000,
        "category": "movies",
        "description": "A fixture item used only inside the embedding tests to check positions and weights in the vector space directly and precisely today.",
        "tags": ["slow-burn", "atmospheric", "lyrical"],
        "themes": [{"name": "memory", "weight": 1.0}],
        "attributes": {"intensity": 0.5, "warmth": 0.5, "complexity": 0.5, "darkness": 0.5,
                       "playfulness": 0.5, "nostalgia": 0.5, "pace": 0.5, "intimacy": 0.5},
        "era": "era-2000s",
        "setting": ["urban"],
        "popularity": 0.5,
    }
    item.update(overrides)
    return item


class TestEmbed(unittest.TestCase):
    def test_dimension_is_80(self):
        self.assertEqual(len(embed_item(fixture_item())), 80)

    def test_unit_norm(self):
        vec = embed_item(fixture_item())
        norm = math.sqrt(sum(v * v for v in vec))
        self.assertAlmostEqual(norm, 1.0, delta=1e-9)

    def test_determinism(self):
        first = embed_item(fixture_item())
        for _ in range(50):
            self.assertEqual(embed_item(fixture_item()), first)

    def test_block_positions(self):
        vec = embed_item(fixture_item())
        tag_idx = TAG_START + TAGS.index("slow-burn")
        block_a = vec[TAG_START:TAG_START + 36]
        self.assertEqual(max(block_a), vec[tag_idx])
        era_idx = ERA_START + 3  # era-2000s is index 3
        block_d = vec[ERA_START:ERA_START + 6]
        self.assertEqual(max(block_d), vec[era_idx])
        self.assertGreater(vec[tag_idx], 0.0)

    def test_theme_weighting(self):
        primary = fixture_item(themes=[{"name": "memory", "weight": 1.0}])
        secondary = fixture_item(themes=[{"name": "time", "weight": 1.0}, {"name": "memory", "weight": 0.6}])
        idx = THEME_START + THEMES.index("memory")
        self.assertGreater(embed_item(primary)[idx], embed_item(secondary)[idx])

    def test_cosine_properties(self):
        a = embed_item(fixture_item())
        self.assertAlmostEqual(cosine(a, a), 1.0, delta=1e-9)
        b = embed_item(fixture_item(id="mov-other", tags=["raw", "bleak", "epic-scale"],
                                    themes=[{"name": "power", "weight": 1.0}],
                                    era="era-90s", setting=["rural"]))
        self.assertAlmostEqual(cosine(a, b), cosine(b, a), delta=1e-12)
        # Hand computed expectation from block weights for a pair that
        # shares only Block C (all attributes 0.5 in both).
        # Weighted Block C contribution: 8 dims * (0.5*0.8)^2 = 8 * 0.16 = 1.28
        # Norm squared of a: tags 3 * 1.0 + themes 1.4^2 + 1.28 + era 0.25 + setting 0.25
        na2 = 3 * 1.0 + 1.4 ** 2 + 1.28 + 0.25 + 0.25
        # b: tags 3, themes 1.4^2, same Block C, era 0.25, setting 0.25
        nb2 = 3 * 1.0 + 1.4 ** 2 + 1.28 + 0.25 + 0.25
        expected = 1.28 / math.sqrt(na2 * nb2)
        self.assertAlmostEqual(cosine(a, b), expected, delta=1e-9)

    def test_unknown_vocabulary_rejected(self):
        bad = fixture_item(tags=["not-a-real-tag", "atmospheric", "lyrical"])
        with self.assertRaises(CatalogError):
            validate_item(bad)


if __name__ == "__main__":
    unittest.main()
