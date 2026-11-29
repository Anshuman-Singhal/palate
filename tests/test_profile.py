import math
import unittest

from palate.catalog import CatalogStore
from palate.embed import embed_item, cosine, neutral_prior_raw
from palate.profile import build_profile, ProfileError
from tests.fixtures import F1


class TestProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = CatalogStore.from_file()

    def test_centroid_equal_weights(self):
        # Recompute the expected profile from the plan formulas directly.
        picks = F1
        items = [self.store.get(p) for p in picks]
        counts = {}
        for it in items:
            counts[it["category"]] = counts.get(it["category"], 0) + 1
        weights = [1.0 / math.sqrt(counts[it["category"]]) for it in items]
        vecs = [embed_item(it) for it in items]
        total = sum(weights)
        raw = [sum(w * v[d] for w, v in zip(weights, vecs)) / total for d in range(80)]
        alpha = len(picks) / (len(picks) + 3)
        prior = neutral_prior_raw()
        norm_raw = math.sqrt(sum(x * x for x in raw))
        norm_prior = math.sqrt(sum(x * x for x in prior))
        prior_dir = [x * (norm_raw / norm_prior) for x in prior]
        blended = [alpha * raw[d] + (1 - alpha) * prior_dir[d] for d in range(80)]
        nb = math.sqrt(sum(x * x for x in blended))
        expected = [x / nb for x in blended]
        profile = build_profile(self.store, picks)
        for a, b in zip(profile["vector"], expected):
            self.assertAlmostEqual(a, b, delta=1e-9)

    def test_category_balancing(self):
        # 4 movies sharing a tag, 1 book with a different tag.
        # Find a tag shared by 4 F1-adjacent movies is brittle, so use
        # affinity math directly on a constructed pick set from the catalog.
        picks = ["mov-arrival", "mov-in-the-mood-for-love", "mov-eternal-sunshine",
                 "mov-past-lives", "bok-piranesi"]
        profile = build_profile(self.store, picks)
        # slow-burn appears in arrival, in the mood for love, past lives
        # (3 of the 4 movies): affinity = 3 * 1/sqrt(4) = 1.5
        self.assertAlmostEqual(profile["tag_affinity"]["slow-burn"], 3 * (1 / math.sqrt(4)), delta=1e-9)
        # A tag unique to the single book pick gets weight 1/sqrt(1) = 1.0,
        # larger than the 0.5 it would get under plain per-pick counting
        # relative to a movie tag appearing once (1/sqrt(4) = 0.5).
        book = self.store.get("bok-piranesi")
        movie_only_tag = None
        for tag in book["tags"]:
            users = [p for p in picks if tag in self.store.get(p)["tags"]]
            if users == ["bok-piranesi"]:
                self.assertAlmostEqual(profile["tag_affinity"][tag], 1.0, delta=1e-9)
                movie_only_tag = tag
                break
        self.assertIsNotNone(movie_only_tag)

    def test_shrinkage_direction(self):
        small = build_profile(self.store, F1)  # 6 picks
        bigger_picks = F1 + ["mov-interstellar", "mov-in-the-mood-for-love",
                             "mov-eternal-sunshine", "bok-klara-and-the-sun",
                             "bok-the-remains-of-the-day", "mov-blade-runner-2049",
                             "bok-kindred", "mov-2001-a-space-odyssey", "bok-dune"]
        # Dedupe note: blade runner 2049 and dune repeat F1 picks, the
        # profiler dedupes, giving 13 unique picks from the same cluster.
        bigger = build_profile(self.store, bigger_picks)
        self.assertGreater(bigger["pick_count"], small["pick_count"])
        prior = neutral_prior_raw()
        pn = math.sqrt(sum(x * x for x in prior))
        prior_unit = [x / pn for x in prior]
        self.assertGreater(cosine(small["vector"], prior_unit),
                           cosine(bigger["vector"], prior_unit))

    def test_min_and_max_enforced(self):
        with self.assertRaises(ProfileError) as ctx:
            build_profile(self.store, F1[:4])
        self.assertEqual(ctx.exception.code, "too_few_picks")
        many = [it["id"] for it in self.store.all_items()[:16]]
        with self.assertRaises(ProfileError) as ctx:
            build_profile(self.store, many)
        self.assertEqual(ctx.exception.code, "too_many_picks")
        with self.assertRaises(ProfileError) as ctx:
            build_profile(self.store, F1 + ["mov-does-not-exist"])
        self.assertEqual(ctx.exception.code, "unknown_item")
        # Duplicates are deduped before counting
        profile = build_profile(self.store, F1 + [F1[0], F1[1]])
        self.assertEqual(profile["pick_count"], len(F1))

    def test_attribute_means(self):
        picks = F1
        items = [self.store.get(p) for p in picks]
        counts = {}
        for it in items:
            counts[it["category"]] = counts.get(it["category"], 0) + 1
        weights = [1.0 / math.sqrt(counts[it["category"]]) for it in items]
        total = sum(weights)
        profile = build_profile(self.store, picks)
        for key in profile["attribute_means"]:
            expected = sum(w * it["attributes"][key] for w, it in zip(weights, items)) / total
            self.assertAlmostEqual(profile["attribute_means"][key], expected, delta=1e-9)


if __name__ == "__main__":
    unittest.main()
