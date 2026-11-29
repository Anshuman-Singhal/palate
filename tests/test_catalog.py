import unittest

from palate.catalog import CatalogStore, coverage_errors


class TestCatalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = CatalogStore.from_file()

    def test_count_is_128(self):
        self.assertEqual(len(self.store.all_items()), 128)

    def test_coverage_rules_pass(self):
        errors = coverage_errors(self.store.all_items())
        self.assertEqual(errors, [], msg="; ".join(errors))

    def test_search_case_insensitive(self):
        results = self.store.search(query="arrival")
        self.assertTrue(any(it["id"] == "mov-arrival" for it in results))
        results_upper = self.store.search(query="ARRIVAL")
        self.assertEqual([r["id"] for r in results], [r["id"] for r in results_upper])


if __name__ == "__main__":
    unittest.main()
