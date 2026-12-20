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

    def test_category_score_is_the_mean_of_standardised_benchmarks(self):
        cats = catalog.benchmark_categories()
        stats = catalog.benchmark_statistics()
        scale = cats["scale"]
        by_benchmark = {bid: meta["category"]
                        for bid, meta in cats["benchmarks"].items()}
        for model in catalog.models():
            scores = catalog.category_scores(model)
            raw = (model.get("benchmark") or {}).get("scores") or {}
            for category in cats["categories"]:
                if category["id"] == "coding":
                    continue
                zs = []
                for bid, value in raw.items():
                    if by_benchmark.get(bid) != category["id"] or value is None:
                        continue
                    mean, sd = stats[bid]
                    if sd:
                        zs.append((value - mean) / sd)
                if not zs:
                    self.assertIsNone(scores[category["id"]], model["name"])
                else:
                    weight = (len(zs) / (len(zs) + scale["evidence"])) ** 0.5
                    expected = scale["mean"] + scale["step"] * \
                        (sum(zs) / len(zs)) * weight
                    expected = round(max(0.0, min(100.0, expected)), 1)
                    self.assertAlmostEqual(scores[category["id"]], expected,
                                           places=1, msg=model["name"])

    def test_one_easy_benchmark_does_not_lead_a_category(self):
        """Regression: with a plain mean of raw scores, a model scored on
        GPQA Diamond only (the easy, high-scoring test) outranked models
        scored on GPQA Diamond and SimpleQA Verified both."""
        cats = catalog.benchmark_categories()
        for category_id in ("reasoning", "math", "knowledge", "agentic"):
            benchmarks = {bid for bid, meta in cats["benchmarks"].items()
                          if meta["category"] == category_id}
            scored = [(catalog.category_scores(m)[category_id], m)
                      for m in catalog.models()]
            scored = [pair for pair in scored if pair[0] is not None]
            if not scored:
                continue
            self.assertTrue(benchmarks, category_id)
            _score, top = max(scored, key=lambda pair: pair[0])
            have = {bid for bid in (top.get("benchmark") or {}).get("scores") or {}
                    if bid in benchmarks}
            self.assertGreaterEqual(len(have), 2,
                                    f"{category_id} leader {top['name']} has "
                                    f"only {sorted(have)}")

    def test_coding_category_keeps_the_coding_index(self):
        for model in catalog.models():
            index = (model.get("benchmark") or {}).get("coding_index")
            self.assertEqual(catalog.category_scores(model)["coding"], index,
                             model["name"])

    def test_generic_score_is_the_discounted_mean_of_standardised_categories(self):
        cats = catalog.benchmark_categories()
        generic = cats["generic"]["id"]
        category_ids = [c["id"] for c in cats["categories"]]
        scale = cats["scale"]
        mean, sd = catalog.benchmark_statistics()["coding_index"]
        for model in catalog.models():
            scores = catalog.category_scores(model)
            zs = {}
            for cid in category_ids:
                value = scores[cid]
                if value is None:
                    continue
                if cid == "coding":
                    zs[cid] = (value - mean) / sd
                else:
                    zs[cid] = (value - scale["mean"]) / scale["step"]
            if not zs:
                self.assertIsNone(scores[generic], model["name"])
                continue
            weight = (len(zs) / (len(zs) + scale["evidence"])) ** 0.5
            expected = scale["mean"] + scale["step"] * \
                (sum(zs.values()) / len(zs)) * weight
            expected = round(max(0.0, min(100.0, expected)), 1)
            # z is rebuilt from the rounded category score, so allow the
            # rounding step of one category score to carry through
            self.assertAlmostEqual(scores[generic], expected, delta=0.15,
                                   msg=model["name"])

    def test_a_single_category_model_does_not_lead_the_generic_ranking(self):
        """Regression: OpenCode Go listed before ChatGPT under Generic +
        strongest model because DeepSeek V4.1 Flash 1214 (coding score only)
        was the plain mean of its one category."""
        scored = [(catalog.category_scores(m)["overall"], m)
                  for m in catalog.models()]
        scored = [pair for pair in scored if pair[0] is not None]
        scored.sort(key=lambda pair: -pair[0])
        leader = scored[0][1]
        categories = [c["id"] for c in catalog.benchmark_categories()["categories"]]
        have = [c for c in categories
                if catalog.category_scores(leader)[c] is not None]
        self.assertGreaterEqual(len(have), 3,
                                f"generic leader {leader['name']} has only {have}")

    def test_z_scores_match_the_category_scores(self):
        """The picker averages z when several categories are selected, so z
        must encode exactly the standardised category scores (and the coding
        index on the coding-index scale)."""
        cats = catalog.benchmark_categories()
        scale = cats["scale"]
        mean, sd = catalog.benchmark_statistics()["coding_index"]
        for model in catalog.models():
            scores = catalog.category_scores(model)
            zs = catalog.category_z_scores(model)
            for category_id, z in zs.items():
                if category_id == "coding":
                    expected = (scores["coding"] - mean) / sd
                    self.assertAlmostEqual(z, expected, places=6,
                                           msg=model["name"])
                else:
                    expected = scale["mean"] + scale["step"] * z
                    expected = round(max(0.0, min(100.0, expected)), 1)
                    self.assertAlmostEqual(scores[category_id], expected,
                                           delta=0.06, msg=model["name"])
            for category_id, value in scores.items():
                if category_id == "overall":
                    continue
                self.assertEqual(value is None, category_id not in zs,
                                 f"{model['name']} {category_id}")


if __name__ == "__main__":
    unittest.main()
