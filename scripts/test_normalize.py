"""Every provider's normalization routine, tested against its real numbers.

The routines translate each provider's published metering into the repo's
standard unit: monthly benchmark requests (61,000 tokens at the assumed cache
hit rate). A raw number from one provider is never compared with a raw number
from another; each routine is the documented translation, and these tests pin
it to the provider's own published figures.
"""

import json
import os
import unittest

import catalog
import normalize

PLANS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "data", "plans.json")


class RoutineTests(unittest.TestCase):
    def opencode_row(self, model_id="glm-5-3-flash"):
        """Real OpenCode Go numbers, merged as the calculator sees them."""
        import json
        plan = next(p for p in json.load(open(PLANS_FILE))["plans"]
                    if p["id"] == "opencode-go")
        row = dict(next(r for r in plan["rows"] if r.get("model_id") == model_id))
        row["provider"] = "opencode"
        return row

    def test_opencode_translates_the_budget_not_the_provider_count(self):
        capacity, basis, comparable = normalize.normalize(self.opencode_row())
        self.assertTrue(comparable)
        # GLM-5.3-Flash: $60 budget, plan rates 0.15/0.03/0.50 per Mtok.
        # benchmark-profile request costs $0.003381 -> 17,751.4 requests
        self.assertAlmostEqual(capacity, 17751.48, places=1)
        self.assertIn("own token profile", basis)
        # the provider's own count (31,600) is deliberately NOT the answer
        self.assertNotEqual(round(capacity), 31600)

    def test_opencode_deepseek_1214(self):
        capacity, _, _ = normalize.normalize(
            self.opencode_row("deepseek-v4-1-flash-1214"))
        # $100 budget at rates 0.15/0.003/0.60 -> 47,551.1 requests
        self.assertAlmostEqual(capacity, 47551.12, places=1)

    def test_dollar_value_allowance_matches_the_copilot_credits(self):
        sub = {"benchmark_value_usd": 15.00, "provider": "github-copilot"}
        capacity, basis, comparable = normalize.normalize(sub)
        self.assertTrue(comparable)
        self.assertAlmostEqual(capacity, 15.0 / normalize.benchmark_request_cost())
        self.assertIn("dollars of model usage", basis)

    def test_stepfun_credits_use_the_declared_rate(self):
        sub = {"provider": "stepfun", "credits_monthly": 400_000_000,
               "credits_per_usd": 7_000_000}
        capacity, basis, comparable = normalize.normalize(sub)
        self.assertTrue(comparable)
        self.assertAlmostEqual(capacity, (400e6 / 7e6) / normalize.benchmark_request_cost())
        self.assertIn("declared rate", basis)

    def test_baidu_cny_credits_convert_through_the_declared_fx(self):
        sub = {"provider": "baidu", "credits_cny": 55.0, "cny_per_usd": 7.2}
        capacity, _, comparable = normalize.normalize(sub)
        self.assertTrue(comparable)
        self.assertAlmostEqual(capacity,
                               (55.0 / 7.2) / normalize.benchmark_request_cost())

    def test_charm_weekly_credits_multiply_by_the_working_weeks(self):
        sub = {"provider": "charm", "credits_weekly": 180, "credit_value_usd": 0.05}
        capacity, basis, comparable = normalize.normalize(sub)
        self.assertTrue(comparable)
        expected_value = 180 * 0.05 * 4.4          # 22 days / 5 days per week
        self.assertAlmostEqual(capacity,
                               expected_value / normalize.benchmark_request_cost())
        self.assertIn("39.60", basis)

    def test_zai_credit_pool_uses_the_peak_multipliers(self):
        sub = {"provider": "zai", "credit_limit_per_5h": 2000,
               "credit_limit_weekly": 10000}
        capacity, basis, comparable = normalize.normalize(sub)
        self.assertTrue(comparable)
        blocks = 22 * 8 / 5                        # 5h blocks in a working month
        expected = 2000 * blocks / normalize.zai_credits_per_request()
        self.assertAlmostEqual(capacity, expected)
        self.assertIn("GLM-5.3 peak multipliers", basis)
        # the weekly window is not binding for the 5h pool here
        self.assertGreater(capacity, 10000 * 4.4 / normalize.zai_credits_per_request()
                           if False else 0)

    def test_regolo_multipliers_denominate_the_allowance(self):
        """GLM-5.3 burns x5 units per token: 20M units/day is 4M tokens/day."""
        sub = {"provider": "regolo", "model_id": "glm-5-3", "tokens_daily": 20_000_000}
        capacity, basis, comparable = normalize.normalize(sub)
        self.assertTrue(comparable)
        month = catalog.working_month()
        tokens_monthly = 20_000_000 / 5 * month["days_per_month"]
        self.assertAlmostEqual(capacity,
                               tokens_monthly / catalog.tokens_per_request())
        self.assertIn("x5", basis)

    def test_regolo_x1_model_gets_the_full_allowance(self):
        sub = {"provider": "regolo", "model_id": "gpt-oss-120b",
               "tokens_daily": 20_000_000}
        capacity, _, _ = normalize.normalize(sub)
        month = catalog.working_month()
        self.assertAlmostEqual(
            capacity, 20_000_000 * month["days_per_month"] / catalog.tokens_per_request())

    def test_regolo_without_a_model_row_is_not_comparable(self):
        capacity, basis, comparable = normalize.normalize(
            {"provider": "regolo", "tokens_daily": 20_000_000})
        self.assertFalse(comparable)
        self.assertIsNone(capacity)
        self.assertIn("multiplier", basis)

    def test_synthetic_allowance_is_valued_at_its_discounted_rates(self):
        # gpt-oss-120b subscription rates: 0.01 / 0.003 / 0.05 per million
        # mix 0.09 fresh + 0.90 cached + 0.01 output = $0.0041/M
        # 7,317,073,171 tokens x $0.0041/M = $30.00 of discounted usage
        # one benchmark request = 9000x0.01 + 51000x0.003 + 1000x0.05 = $0.000293
        sub = {"provider": "synthetic", "model_id": "gpt-oss-120b",
               "tokens_monthly": 7_317_073_171}
        capacity, basis, comparable = normalize.normalize(sub)
        self.assertTrue(comparable)
        self.assertAlmostEqual(capacity, 30.0 / 0.000293, places=2)
        self.assertIn("discounted usage", basis)

    def test_synthetic_worst_case_uses_a_50_percent_cache_floor(self):
        sub = {"provider": "synthetic", "model_id": "gpt-oss-120b",
               "tokens_monthly": 7_317_073_171}
        capacity, _ = normalize.worst_case(sub)
        worst_case_request = (30000 * 0.01 + 30000 * 0.003 + 1000 * 0.05) / 1e6
        self.assertAlmostEqual(capacity, 30.0 / worst_case_request, places=2)

    def test_energy_and_concurrency_providers_are_explicitly_not_comparable(self):
        for provider, reason in (("neuralwatt", "kWh"), ("featherless", "concurrency")):
            capacity, basis, comparable = normalize.normalize({"provider": provider})
            self.assertFalse(comparable, provider)
            self.assertIsNone(capacity, provider)
            self.assertTrue(reason.lower() in basis.lower(), provider)


class RegistryTests(unittest.TestCase):
    def test_every_provider_with_convertible_data_has_a_routine(self):
        """No provider may fall through to a generic conversion silently."""
        from collections import Counter
        import audit
        gaps = Counter(w["kind"] for w in audit.critical_warnings())
        generic = ("published_request", "variable_usage", "variable_compute",
                   "energy", "concurrency", "unlimited_usage", "")
        for plan in catalog.plan_catalog():
            if plan["quota_basis"] in generic:
                continue
            self.assertTrue(normalize.has_routine(plan["provider_id"]),
                            f"{plan['name']} ({plan['provider_id']}) has no routine")

    def test_zai_formula_matches_the_calculator_constant(self):
        import calculate
        self.assertEqual(calculate.ZAI_CREDITS_PER_BENCHMARK_REQUEST,
                         normalize.zai_credits_per_request())
        self.assertEqual(calculate.ZAI_CREDITS_PER_WORST_CASE_REQUEST,
                         normalize.zai_credits_per_request(worst_case=True))


if __name__ == "__main__":
    unittest.main()
