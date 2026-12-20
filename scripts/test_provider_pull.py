"""Tests for the provider pull library, runner and first provider parser."""

import importlib.util
import os
import unittest
from datetime import date

import provider_pull
import refresh_providers

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_pull_module(provider_id):
    path = os.path.join(ROOT, "providers", provider_id, "pull.py")
    spec = importlib.util.spec_from_file_location(f"{provider_id}_pull", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_awan_module():
    return load_pull_module("awan")


class LibraryTests(unittest.TestCase):
    def test_html_to_text_strips_markup_and_scripts(self):
        text = provider_pull.html_to_text(
            "<p>Hello&nbsp;<b>world</b></p><script>x()</script>")
        self.assertEqual(text, "Hello world")

    def test_compare_plans_reports_changed_and_new_fields(self):
        observed = {"plans": {"awan-llm-core": {
            "cost": 6.0,
            "rows": [{"variant": "small models", "limit_daily": 5000}],
        }}}
        diffs = provider_pull.compare_plans("awan", observed)
        paths = {diff["path"] for diff in diffs}
        self.assertIn("plans.awan-llm-core.cost", paths)
        self.assertEqual(len(diffs), 1)

    def test_compare_plans_ignores_unobserved_fields(self):
        observed = {"plans": {"awan-llm-core": {"cost": 5.0}}}
        self.assertEqual(provider_pull.compare_plans("awan", observed), [])

    def test_compare_plans_flags_an_unknown_plan(self):
        observed = {"plans": {"awan-new-tier": {"cost": 99.0}}}
        diffs = provider_pull.compare_plans("awan", observed)
        self.assertEqual(diffs[0]["path"], "plans.awan-new-tier")
        self.assertIsNone(diffs[0]["current"])

    def test_fetch_page_reports_each_failed_mode(self):
        with self.assertRaises(provider_pull.FetchError) as caught:
            provider_pull.fetch_page(
                "https://example.com", "awan", ("bogus",))
        self.assertIn("bogus", str(caught.exception))


class AwanPullTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_awan_module()
        fixture = os.path.join(ROOT, "providers", "awan", "fixtures",
                               "pricing.html")
        with open(fixture, encoding="utf-8") as handle:
            cls.fixture = handle.read()

    def test_parsed_fixture_matches_current_data(self):
        observed = self.module.parse(self.fixture)
        self.assertEqual(provider_pull.compare_plans("awan", observed), [])
        self.assertEqual(observed["plans"]["awan-llm-core"]["cost"], 5.0)
        self.assertEqual(observed["plans"]["awan-llm-max"]["quota_basis"],
                         "unlimited_usage")

    def test_parsed_change_is_reported_as_a_diff(self):
        changed = self.fixture.replace("5,000 req/day", "6,000 req/day")
        observed = self.module.parse(changed)
        diffs = provider_pull.compare_plans("awan", observed)
        self.assertEqual(
            [diff["path"] for diff in diffs],
            ["plans.awan-llm-core.rows[small models].limit_daily"])
        self.assertEqual(diffs[0]["current"], 5000)
        self.assertEqual(diffs[0]["observed"], 6000)


class ProviderFixtureTests(unittest.TestCase):
    """Every pull script must confirm the current data from its own fixture."""

    FIXTURES = {
        "charm": "pricing.md",
        "devpass": "pricing.html",
        "ollama": "pricing.html",
        "regolo": "pricing.html",
        "standard-compute": "pricing.html",
        "synthetic": "pricing.html",
    }

    def test_fixture_parses_to_the_current_data(self):
        for provider_id, fixture_name in self.FIXTURES.items():
            module = load_pull_module(provider_id)
            path = os.path.join(ROOT, "providers", provider_id, "fixtures",
                                fixture_name)
            with open(path, encoding="utf-8") as handle:
                observed = module.parse(handle.read())
            self.assertEqual(provider_pull.compare_plans(provider_id, observed),
                             [], provider_id)

    def test_changed_price_fixture_is_reported_as_a_diff(self):
        module = load_pull_module("devpass")
        path = os.path.join(ROOT, "providers", "devpass", "fixtures",
                            "pricing.html")
        with open(path, encoding="utf-8") as handle:
            fixture = handle.read()
        observed = module.parse(fixture.replace("$ 58", "$ 68"))
        diffs = provider_pull.compare_plans("devpass", observed)
        self.assertEqual([diff["path"] for diff in diffs],
                         ["plans.devpass-lite.rows"])


class RunnerTests(unittest.TestCase):
    def test_stale_selection_uses_the_assumption_limit(self):
        # All current providers were retrieved recently; far future is stale.
        future = date(2099, 1, 1)
        stale = refresh_providers.stale_provider_ids(as_of=future)
        self.assertEqual(set(stale), set(refresh_providers.provider_ids()))

    def test_run_provider_reports_missing_script(self):
        result = refresh_providers.run_provider("not-a-real-provider")
        self.assertEqual(result["status"], "no_script")


if __name__ == "__main__":
    unittest.main()
