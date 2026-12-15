"""Invariants for the data in data/. These are the checks that make a single
source of truth safe: every reference resolves, every id is unique, and no
fact is silently paired with a name that does not exist.
"""

import unittest

import catalog


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.provider_ids = {p["id"] for p in catalog.providers()}
        cls.model_ids = {m["id"] for m in catalog.models()}
        cls.plans = catalog.plans()

    def test_ids_are_unique(self):
        plan_ids = [p["id"] for p in self.plans]
        self.assertEqual(len(plan_ids), len(set(plan_ids)), "duplicate plan id")
        names = [p["name"] for p in self.plans]
        self.assertEqual(len(names), len(set(names)), "duplicate plan name")

    def test_provider_ids_exist(self):
        for plan in self.plans:
            self.assertIn(plan["provider"], self.provider_ids, plan["name"])

    def test_every_referenced_model_exists(self):
        for plan in self.plans:
            for model_id in plan.get("lineup", []):
                self.assertIn(model_id, self.model_ids, plan["name"])
            for row in plan["rows"]:
                if row.get("model_id"):
                    self.assertIn(row["model_id"], self.model_ids, row["solution"])

    def test_api_offers_reference_known_models(self):
        for offer in catalog.api_offers():
            self.assertIn(offer["provider"], self.provider_ids, offer["name"])
            self.assertIn(offer["model_id"], self.model_ids, offer["name"])

    def test_openrouter_ids_are_not_claimed_twice(self):
        seen = {}
        for item in catalog.models():
            for openrouter_id in item.get("openrouter_ids", []):
                self.assertNotIn(openrouter_id, seen, "two models claim it")
                seen[openrouter_id] = item["id"]

    def test_plan_rows_resolve_to_a_plan(self):
        for row in catalog.plan_rows():
            self.assertTrue(row["plan_id"])
            record = catalog.plan(row["plan_id"])
            self.assertIsNotNone(record.get("cost", record.get("cost_cny")))

    def test_model_names_resolve_back_to_their_id(self):
        # the wizard and reports look models up by display name
        for item in catalog.models():
            self.assertEqual(catalog.model_id_for(item["name"]), item["id"])

    def test_every_provider_has_a_retrieval_date(self):
        from datetime import date
        for provider in catalog.providers():
            self.assertRegex(provider.get("retrieved", ""), r"^\d{4}-\d{2}-\d{2}$",
                             provider["label"])
            self.assertLessEqual(date.fromisoformat(provider["retrieved"]),
                                 date.today(), provider["label"])

    def test_assumptions_are_present(self):
        assumptions = catalog.assumptions()
        for key in ("request_profile", "working_month", "benchmark_model",
                    "coding_tiers", "flash_model", "budget_cap_usd",
                    "provider_stale_after_days"):
            self.assertIn(key, assumptions)


if __name__ == "__main__":
    unittest.main()
