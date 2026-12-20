"""model_value_ranking.csv must cover every offering of every subscription model."""

import csv
import json
import os
import unittest

import make_reports

REPORT = os.path.join(make_reports.REPORTS_DIR, "model_value_ranking.csv")


class ModelValueRankingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(REPORT, newline="", encoding="utf-8") as handle:
            cls.rows = list(csv.DictReader(handle))
        cls.by_model = {}
        for row in cls.rows:
            cls.by_model.setdefault(row["Model"], []).append(row)

    def test_every_model_has_a_subscription_offering(self):
        for model, rows in self.by_model.items():
            self.assertIn("Subscription", [r["Type"] for r in rows], model)

    def test_single_offering_models_are_kept(self):
        single = [m for m, rows in self.by_model.items() if len(rows) == 1]
        self.assertTrue(single, "models with one plan must not be dropped")

    def test_every_openrouter_endpoint_of_a_model_is_listed(self):
        with open(make_reports.ENDPOINTS_CACHE_FILE, encoding="utf-8") as handle:
            endpoints = json.load(handle)
        rows = self.by_model["DeepSeek V4.1 Flash 1214"]
        api_rows = [r for r in rows if r["Type"] == "API"]
        listed = len(endpoints["deepseek/deepseek-v4.1-flash-1214"])
        self.assertGreaterEqual(len(api_rows), listed)

    def test_best_for_model_is_the_cheapest_offering(self):
        for model, rows in self.by_model.items():
            costs = [float(r["Cost per Request ($)"]) for r in rows
                     if r["Cost per Request ($)"]]
            best = [r for r in rows if r["Best for Model"] == "yes"]
            self.assertEqual(len(best), 1, model)
            self.assertEqual(best[0]["Rank in Model"], "1", model)
            if costs and best[0]["Cost per Request ($)"]:
                self.assertAlmostEqual(float(best[0]["Cost per Request ($)"]),
                                       min(costs), places=9)


if __name__ == "__main__":
    unittest.main()
