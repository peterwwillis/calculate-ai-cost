import unittest

from calculate import _subscription_result, calculate_api_cost_per_request, get_subscriptions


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

    def test_non_request_plans_are_not_given_published_cpr(self):
        for name in ("Standard Compute Standard", "Featherless Premium", "Ollama Cloud Pro"):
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


if __name__ == "__main__":
    unittest.main()
