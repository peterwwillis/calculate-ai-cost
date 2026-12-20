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


class RankingReportPriceOrderTests(unittest.TestCase):
    def read(self, name):
        path = os.path.join(make_reports.REPORTS_DIR, name)
        with open(path, newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle))

    def assert_price_ascending(self, report, column):
        rows = self.read(report)
        prices = [float(r[column]) for r in rows if r[column]]
        self.assertEqual(prices, sorted(prices), f"{report} is not cheapest first")

    def test_monthly_cost_reports_are_cheapest_first(self):
        for report in ("subscription_value_ranking.csv",
                       "subscription_worst_case_ranking.csv",
                       "coding_plan_value.csv",
                       "subscription_vs_api_break_even.csv",
                       "rate_limit_bottlenecks.csv"):
            with self.subTest(report=report):
                self.assert_price_ascending(report, "Monthly Cost ($)")

    def test_best_case_ranking_is_cheapest_first(self):
        self.assert_price_ascending("best_case_ranking.csv",
                                    "Best-case Cost per Request ($)")

    def test_budget_tiers_keep_budget_order_and_sort_by_price_inside(self):
        rows = self.read("budget_tiers.csv")
        budgets = [int(r["Budget ($)"]) for r in rows]
        self.assertEqual(budgets, sorted(budgets))
        by_budget = {}
        for row in rows:
            by_budget.setdefault(row["Budget ($)"], []).append(
                float(row["Monthly Cost ($)"]))
        for budget, prices in by_budget.items():
            self.assertEqual(prices, sorted(prices),
                             f"budget ${budget} is not cheapest first")

    def test_model_value_ranking_rows_are_cheapest_first(self):
        rows = self.read("model_value_ranking.csv")
        prices = [float(r["Cost per Request ($)"]) for r in rows
                  if r["Cost per Request ($)"]]
        self.assertEqual(prices, sorted(prices))
        seen_blank = False
        for row in rows:
            if row["Cost per Request ($)"]:
                self.assertFalse(seen_blank, "priced rows must come before blank prices")
            else:
                seen_blank = True
        by_model = {}
        for row in rows:
            by_model.setdefault(row["Model"], []).append(int(row["Rank in Model"]))
        for model, ranks in by_model.items():
            self.assertEqual(sorted(ranks), list(range(1, len(ranks) + 1)), model)


if __name__ == "__main__":
    unittest.main()
