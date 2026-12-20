import csv
import json
import os
import unittest

import catalog
from calculate import (CSV_OUTPUT_FILE, _subscription_result,
                       calculate_api_cost_per_request,
                       cheapest_openrouter_endpoint,
                       endpoint_solution_name, get_subscriptions,
                       is_batch_api)

CSV_FILE = CSV_OUTPUT_FILE
ENDPOINTS_CACHE = CSV_FILE.replace("subscription_vs_api_comparison.csv",
                                   "openrouter_endpoints_cache.json")


class SubscriptionDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.subscriptions = {sub["name"]: sub for sub in get_subscriptions()}

    def test_subscription_names_are_unique(self):
        names = [sub["name"] for sub in get_subscriptions()]
        self.assertEqual(len(names), len(set(names)))

    def test_multiple_quotas_use_the_binding_capacity(self):
        result = _subscription_result(self.subscriptions["Alibaba Cloud Studio Pro"])
        self.assertEqual(result["Effective_Monthly_Capacity"], 90000)
        self.assertAlmostEqual(result["Cost_Per_Request"], 50 / 90000)

        byteplus = _subscription_result(self.subscriptions["BytePlus Lite"])
        self.assertEqual(byteplus["Limit_5h"], 1900)
        self.assertEqual(byteplus["Limit_Weekly"], 12000)
        self.assertEqual(byteplus["Limit_Monthly"], 24000)
        self.assertEqual(byteplus["Effective_Monthly_Capacity"], 24000)

    def test_non_request_plans_are_not_given_published_cpr(self):
        for name in ("Standard Compute Standard", "Featherless Chat", "Ollama Cloud Pro"):
            result = _subscription_result(self.subscriptions[name])
            self.assertIsNone(result["Cost_Per_Request"], name)

    def test_only_published_request_quotas_get_published_cpr(self):
        for subscription in get_subscriptions():
            result = _subscription_result(subscription)
            if subscription.get("quota_basis") == "published_request":
                self.assertIsNotNone(result["Cost_Per_Request"], subscription["name"])
            else:
                self.assertIsNone(result["Cost_Per_Request"], subscription["name"])

    def test_credit_benchmark_is_separate_from_published_cpr(self):
        result = _subscription_result(self.subscriptions["Z.ai Pro (GLM-5.3 benchmark)"])
        self.assertIsNone(result["Cost_Per_Request"])
        self.assertIsNotNone(result["Benchmark_Cost_Per_Request"])
        self.assertEqual(result["Credits_5h"], 12000)

    def test_opencode_publishes_current_model_request_estimates(self):
        opencode = [sub for sub in get_subscriptions() if sub["name"].startswith("OpenCode Go (")]
        # 27 counted models; the three unlimited ones have no request denominator.
        self.assertEqual(len(opencode), 27)
        names = {sub["model"] for sub in opencode}
        self.assertIn("DeepSeek V4.1 Flash 1214", names)
        self.assertIn("GLM-5.3-Flash", names)
        # models the plan no longer offers
        self.assertNotIn("MiMo-V2.5", names)
        self.assertNotIn("Kimi K2.6", names)

        result = _subscription_result(self.subscriptions["OpenCode Go (DeepSeek V4.1 Flash 1214)"])
        self.assertEqual(result["Quota_Basis"], "published_model_estimate")
        # the published count keeps its own columns
        self.assertEqual(result["Limit_5h"], 43300)
        self.assertEqual(result["Limit_Monthly"], 216500)
        # the comparable figure is what the plan's own $100 budget buys at the
        # benchmark profile with the plan's own rates - the provider counts
        # requests on its own lighter token profile, so 216,500 cannot be
        # compared across providers (it would cost $455 of a $100 budget)
        self.assertAlmostEqual(result["Benchmark_Monthly_Requests"], 47551.12, places=1)
        self.assertIn("own token profile", result["Benchmark_Basis"])
        self.assertEqual(result["Model_Usage_Budget_USD"], 100.0)
        self.assertEqual(result["Benchmark_Tokens_Per_Request"], 61000)

    def test_opencode_limits_follow_the_published_5h_estimate(self):
        # The console states the 5-hour limit is 20% of the monthly allowance
        # and the weekly limit is 50%, so both follow from the 5-hour figure.
        for sub in get_subscriptions():
            if not sub["name"].startswith("OpenCode Go ("):
                continue
            self.assertEqual(sub["limit_weekly"], int(sub["limit_per_5h"] * 2.5), sub["model"])
            self.assertEqual(sub["limit_monthly"], sub["limit_per_5h"] * 5, sub["model"])

    def test_opencode_worst_case_uses_the_plans_own_rates(self):
        # Prices must be OpenCode's, not another seller's: the plan's per-token
        # rates divided into its monthly dollar limit have to reproduce its own
        # published request estimate. The console says the 5-hour limit is 20%
        # of the monthly allowance, so monthly requests = 5 x the 5-hour count.
        from calculate import BENCHMARK_REQUEST_TOKENS  # noqa: F401
        share_input = (60000 * 0.85) / 1000000
        share_output = 1000 / 1000000
        for sub in get_subscriptions():
            if not sub["name"].startswith("OpenCode Go ("):
                continue
            monthly_requests = sub["limit_per_5h"] * 5
            cached_share = (60000 * 0.15) / 1000000
            alt = (share_input * sub["worst_case_input_price_per_million"]
                   + cached_share * sub["worst_case_cached_price_per_million"]
                   + share_output * sub["worst_case_output_price_per_million"])
            # A worst case must never beat the published typical estimate.
            self.assertLessEqual(sub["usage_budget_usd"] / alt, monthly_requests * 1.05,
                                 sub["model"])

    def test_opencode_prices_match_the_plan_page(self):
        # Spot-check the rates transcribed from the console's Pricing table.
        def rate(model, field):
            return self.subscriptions[f"OpenCode Go ({model})"][field]
        self.assertAlmostEqual(rate("GLM-5.3", "worst_case_output_price_per_million"), 4.40)
        self.assertAlmostEqual(rate("GLM-5.3", "worst_case_input_price_per_million"), 1.40)
        self.assertAlmostEqual(rate("Hy4 flash", "worst_case_output_price_per_million"), 0.281)
        self.assertAlmostEqual(rate("LongCat 2.5", "worst_case_cached_price_per_million"), 0.006)

    def test_opencode_lineup_comes_from_the_data_file(self):
        plan = catalog.plan("opencode-go")
        row_models = {row["model_id"] for row in plan["rows"]}
        self.assertEqual(len(plan["rows"]), 27)
        self.assertEqual(row_models, set(plan["lineup"]))
        self.assertEqual(len(plan["lineup_uncounted"]), 4)
        self.assertEqual(plan["retrieved"], "2026-12-14")

    def test_kimi_tracks_shared_membership_credits(self):
        self.assertEqual(self.subscriptions["Kimi Moderato"]["credits_monthly"], 60)
        self.assertEqual(self.subscriptions["Kimi Allegretto"]["credits_monthly"], 150)
        self.assertEqual(self.subscriptions["Kimi Allegro"]["credits_monthly"], 360)
        self.assertEqual(self.subscriptions["Kimi Vivace"]["credits_monthly"], 720)

    def test_batch_endpoints_are_skipped(self):
        self.assertTrue(is_batch_api("deepseek/deepseek-v4.1-flash:batch"))
        self.assertTrue(is_batch_api("deepseek/deepseek-v4.1-flash-1017:BATCH"))
        self.assertFalse(is_batch_api("deepseek/deepseek-v4.1-flash"))
        with open(CSV_FILE, newline="", encoding="utf-8") as handle:
            batch = [row["Model"] for row in csv.DictReader(handle)
                     if is_batch_api(row["Model"])]
        self.assertEqual(batch, [], "batch pricing is in the comparison - run: make")

    def test_cheapest_openrouter_endpoint_ranks_by_request_cost(self):
        endpoints = [
            {"provider": "Relace", "tag": "relace/prime",
             "quantization": "unknown", "prompt": "0.00000002",
             "completion": "0.0000001", "input_cache_read": "0.000000014"},
            {"provider": "ModelRun", "tag": "modelrun/fp4",
             "quantization": "fp4", "prompt": "0.000000035",
             "completion": "0.00000022", "input_cache_read": "0.000000001"},
        ]
        cost, endpoint = cheapest_openrouter_endpoint(endpoints)
        self.assertEqual(endpoint["provider"], "ModelRun")
        self.assertAlmostEqual(cost, 0.000586, places=6)
        self.assertEqual(
            endpoint_solution_name("DeepSeek: DeepSeek V4.1 Flash 1214", endpoint),
            "ModelRun: DeepSeek V4.1 Flash 1214 (fp4)")

    def test_openrouter_row_uses_the_cheapest_endpoint_price(self):
        with open(ENDPOINTS_CACHE, encoding="utf-8") as handle:
            endpoints = json.load(handle)
        with open(CSV_OUTPUT_FILE, newline="", encoding="utf-8") as handle:
            rows = {row["Model"]: row for row in csv.DictReader(handle)
                    if row["Type"] == "API"}
        model_id = "deepseek/deepseek-v4.1-flash-1214"
        cost, endpoint = cheapest_openrouter_endpoint(endpoints[model_id])
        row = rows[model_id]
        self.assertTrue(row["Solution"].startswith(endpoint["provider"] + ":"))
        self.assertAlmostEqual(float(row["Cost per Request ($) - exact/comparable"]),
                               cost, places=6)

    def test_openrouter_cached_input_field_is_used(self):
        explicit = calculate_api_cost_per_request({
            "prompt": "0.000001",
            "input_cache_read": "0.0000001",
            "completion": "0.000001",
        })
        fallback = calculate_api_cost_per_request({
            "prompt": "0.000001",
            "completion": "0.000001",
        })
        self.assertLess(explicit, fallback)

    def test_awan_quotas_match_current_model_size_tiers(self):
        self.assertEqual(self.subscriptions["Awan LLM Lite (small models)"]["cost"], 0.0)
        self.assertEqual(self.subscriptions["Awan LLM Core (small models)"]["limit_daily"], 5000)
        self.assertEqual(self.subscriptions["Awan LLM Core (small models)"]["cost"], 5.0)
        self.assertNotIn("limit_daily", self.subscriptions["Awan LLM Max"])

    def test_removed_or_unavailable_plans_are_not_tracked(self):
        names = self.subscriptions
        self.assertNotIn("BlackBox Pro", names)
        self.assertNotIn("Cerebras Code Pro", names)
        self.assertNotIn("Synthetic 5-Pack", names)
        self.assertNotIn("Synthetic 10-Pack", names)
        self.assertNotIn("Charm Hyper Free (Pay As You Go)", names)
        self.assertFalse([n for n in names if n.startswith("Charm Hyper Free")])


if __name__ == "__main__":
    unittest.main()
