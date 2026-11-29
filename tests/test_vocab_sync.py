import os
import re
import unittest

from palate.vocab import DISPLAY_NAMES


class TestVocabSync(unittest.TestCase):
    def test_browser_vocab_matches_python(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(root, "web", "vocab-display.js")
        with open(path, "r", encoding="utf-8") as fh:
            text = fh.read()
        js_slugs = set(re.findall(r'"([a-z0-9\-]+)":', text))
        self.assertEqual(js_slugs, set(DISPLAY_NAMES.keys()))


if __name__ == "__main__":
    unittest.main()
