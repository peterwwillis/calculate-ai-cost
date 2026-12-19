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
                    "provider_stale_after_days", "benchmark_categories"):
            self.assertIn(key, assumptions)

    # ---- benchmark categories ---------------------------------------

    def test_category_benchmarks_are_registered_and_scored(self):
        cats = catalog.benchmark_categories()
        categories = {c["id"] for c in cats["categories"]}
        self.assertIn("coding", categories)
        for benchmark_id, meta in cats["benchmarks"].items():
            self.assertIn(meta["category"], categories, benchmark_id)
            self.assertTrue(meta["label"], benchmark_id)
        # every score a model carries belongs to a registered benchmark
        for model in catalog.models():
            for benchmark_id in (model.get("benchmark") or {}).get("scores") or {}:
                self.assertIn(benchmark_id, cats["benchmarks"], model["name"])

    def test_category_score_is_the_mean_of_its_benchmarks(self):
        cats = catalog.benchmark_categories()
        by_benchmark = {bid: meta["category"]
                        for bid, meta in cats["benchmarks"].items()}
        for model in catalog.models():
            scores = catalog.category_scores(model)
            raw = (model.get("benchmark") or {}).get("scores") or {}
            for category in cats["categories"]:
                if category["id"] == "coding":
                    continue
                values = [v for bid, v in raw.items()
                          if by_benchmark.get(bid) == category["id"]]
                if not values:
                    self.assertIsNone(scores[category["id"]], model["name"])
                else:
                    self.assertAlmostEqual(
                        scores[category["id"]],
                        round(sum(values) / len(values), 1), places=1,
                        msg=model["name"])

    def test_coding_category_keeps_the_coding_index(self):
        for model in catalog.models():
            index = (model.get("benchmark") or {}).get("coding_index")
            self.assertEqual(catalog.category_scores(model)["coding"], index,
                             model["name"])

    def test_generic_score_is_the_mean_of_the_categories(self):
        generic = catalog.benchmark_categories()["generic"]["id"]
        category_ids = [c["id"] for c in
                        catalog.benchmark_categories()["categories"]]
        for model in catalog.models():
            scores = catalog.category_scores(model)
            present = [scores[cid] for cid in category_ids
                       if scores[cid] is not None]
            if not present:
                self.assertIsNone(scores[generic], model["name"])
            else:
                self.assertAlmostEqual(scores[generic],
                                       round(sum(present) / len(present), 1),
                                       places=1, msg=model["name"])


if __name__ == "__main__":
    unittest.main()
