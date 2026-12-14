"""The markdown tables must match data/. Regenerate, do not hand-edit."""

import unittest

import make_docs


class GeneratedDocsTests(unittest.TestCase):
    def test_generated_regions_are_current(self):
        stale = make_docs.rewrite(check=True)
        self.assertEqual(stale, [], "stale generated docs - run: make docs")

    def test_every_marked_region_has_a_renderer(self):
        for path, name, _render in make_docs.REGIONS:
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn(make_docs.BEGIN.format(name), text, path)
            self.assertIn(make_docs.END.format(name), text, path)

    def test_price_and_count_formatting(self):
        self.assertEqual(make_docs.money(20.0), "$20")
        self.assertEqual(make_docs.money(6.99), "$6.99")
        self.assertEqual(make_docs.count(1900), "1,900")
        self.assertEqual(make_docs.count(55.0), "55")
        self.assertEqual(make_docs.per_token_price(0.000002), "$0.000002")
        self.assertEqual(make_docs.per_token_price(0.0000002), "$0.0000002")
        self.assertEqual(make_docs._tokens([400_000_000]), "400M")
        self.assertEqual(make_docs._tokens([1_600_000_000]), "1.6B")


if __name__ == "__main__":
    unittest.main()
