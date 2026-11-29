import json
import unittest

import server as server_module
from palate.catalog import CatalogStore
from tests.fixtures import F1


class TestApi(unittest.TestCase):
    """Direct handler calls, per the plan's preferred approach."""

    @classmethod
    def setUpClass(cls):
        cls.store = CatalogStore.from_file()

    def test_catalog_list_returns_128(self):
        status, payload = server_module.handle_catalog(self.store, {})
        self.assertEqual(status, 200)
        self.assertEqual(payload["count"], 128)

    def test_catalog_search_case_insensitive(self):
        status, payload = server_module.handle_catalog(self.store, {"q": ["ARRIVAL"]})
        self.assertEqual(status, 200)
        self.assertTrue(any(it["id"] == "mov-arrival" for it in payload["items"]))

    def test_catalog_bad_limit(self):
        status, payload = server_module.handle_catalog(self.store, {"limit": ["abc"]})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "bad_request")

    def test_profile_happy_path(self):
        body = json.dumps({"picks": F1}).encode()
        status, payload = server_module.handle_profile(self.store, body)
        self.assertEqual(status, 200)
        self.assertEqual(payload["pick_count"], len(F1))
        self.assertNotIn("vector", payload)

    def test_profile_errors(self):
        cases = [
            ({"picks": F1[:3]}, "too_few_picks"),
            ({"picks": [it["id"] for it in self.store.all_items()[:16]]}, "too_many_picks"),
            ({"picks": F1 + ["mov-nope"]}, "unknown_item"),
            ({"picks": "not-a-list"}, "bad_request"),
        ]
        for body_obj, code in cases:
            body = json.dumps(body_obj).encode()
            status, payload = server_module.handle_profile(self.store, body)
            self.assertEqual(status, 400, msg=code)
            self.assertEqual(payload["error"]["code"], code, msg=code)
        status, payload = server_module.handle_profile(self.store, b"not json")
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "bad_request")

    def test_recommendations_shape(self):
        body = json.dumps({"picks": F1}).encode()
        status, payload = server_module.handle_recommendations(self.store, body)
        self.assertEqual(status, 200)
        groups = payload["recommendations"]
        self.assertEqual([g["category"] for g in groups],
                         ["movies", "albums", "books", "restaurants"])
        for group in groups:
            self.assertEqual(len(group["picks"]), 3)
            for pick in group["picks"]:
                self.assertIn("explanation", pick)
                self.assertIn(pick["kind"], {"safe", "stretch"})

    def test_card_share_path(self):
        body = json.dumps({"picks": F1}).encode()
        status, payload = server_module.handle_card(self.store, body)
        self.assertEqual(status, 200)
        expected = "/card.html?p=" + ",".join(F1)
        self.assertEqual(payload["share_path"], expected)
        self.assertEqual(len(payload["fingerprint"]), 8)


if __name__ == "__main__":
    unittest.main()
