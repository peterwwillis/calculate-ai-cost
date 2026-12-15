"""The audit must catch every class of missing fact.

These tests exist because of the 2026-12-15 failure: DeepSeek V4.1 Flash 1214
had the largest allowance on OpenCode Go but no benchmark score, the wizard's
strong-flash filter dropped it silently, and the ranking fell to a weaker
model. A silent gap decided a winner. The rules below make that impossible:
for every plan row's model, either the facts exist or a CRITICAL warning
names the gap - never silence.
"""

import unittest
from datetime import date
from unittest import mock

import audit
import catalog


class AuditRealDataTests(unittest.TestCase):
    """The shipped data: every gap must be warned, nothing may be silent."""

    @classmethod
    def setUpClass(cls):
        cls.warnings = audit.critical_warnings()
        cls.warner = mock.patch.object(audit, "critical_warnings",
                                       return_value=cls.warnings)

    def test_every_warning_is_complete(self):
        for warning in self.warnings:
            self.assertIn(warning["kind"], audit.KNOWN_KINDS, warning)
            self.assertTrue(warning["detail"], warning)

    def test_plan_row_models_are_scored_or_warned(self):
        """The exact 1214 failure class: a model carrying a plan's capacity
        must either have scores or appear as a no-benchmark warning."""
        warned = {w["model"] for w in self.warnings if w["kind"] == "no-benchmark"}
        for plan in catalog.plans():
            for row in plan["rows"]:
                if not row.get("model_id"):
                    continue
                model = catalog.model(row["model_id"])
                benchmark = model.get("benchmark") or {}
                scored = any(benchmark.get(k) for k in
                             ("coding_index", "swe_verified", "terminal_bench"))
                self.assertTrue(
                    scored or model["name"] in warned,
                    f"{plan['name']} row {model['name']} has no scores and no warning")

    def test_plan_row_models_are_priced_or_warned(self):
        priced = set()
        for warning in self.warnings:
            if warning["kind"] in ("no-price", "partial-price"):
                priced.add(warning["model"])
        for plan in catalog.plans():
            for row in plan["rows"]:
                if not row.get("model_id"):
                    continue
                model = catalog.model(row["model_id"])
                if not model.get("prices_per_million") and not row.get(
                        "worst_case_input_price_per_million"):
                    self.assertIn(model["name"], priced, plan["name"])

    def test_every_plan_without_quota_is_warned(self):
        warned = {w["plan"] for w in self.warnings if w["kind"] == "no-rate-limit"}
        for plan in catalog.plan_catalog():
            if plan["quota_basis"] in ("variable_usage", "variable_compute",
                                       "energy", "concurrency", "unlimited_usage"):
                self.assertIn(plan["name"], warned, plan["name"])

    def test_every_unpublished_lineup_is_warned(self):
        warned = {w["plan"] for w in self.warnings if w["kind"] == "no-lineup"}
        for plan in catalog.plan_catalog():
            if not plan["models"]:
                self.assertIn(plan["name"], warned, plan["name"])

    def test_stale_providers_are_warned(self):
        warned = {w["provider"] for w in self.warnings if w["kind"] == "stale-provider"}
        limit = catalog.assumptions()["provider_stale_after_days"]
        for provider in catalog.providers():
            if provider.get("retrieved"):
                age = (date.today() - date.fromisoformat(provider["retrieved"])).days
                if age > limit:
                    self.assertIn(provider["label"], warned)


class AuditFixtureTests(unittest.TestCase):
    """Synthetic catalogs: each missing fact must produce exactly its warning."""

    def model(self, **over):
        base = {
            "id": "m1", "name": "Model One", "family": "f", "family_label": "F",
            "aliases": [], "openrouter_ids": [],
            "prices_per_million": {"input": 1.0, "cached_input": 0.1, "output": 2.0},
            "benchmark": {"coding_index": 50.0, "swe_verified": None,
                          "terminal_bench": None, "cost_per_solved_usd": None,
                          "evidence": "A", "basis": "b", "notes": ""},
        }
        base.update(over)
        return base

    def plan(self, **over):
        base = {
            "id": "p1", "name": "Plan One", "provider": "prov",
            "cost": 20.0, "source": "s", "notes": "n", "quota_basis": "published_request",
            "estimate": False,
            "lineup": ["m1"], "lineup_basis": "b", "lineup_complete": True,
            "row_model_ids": ["m1"],
            "rows": [{"solution": "Plan One", "model_id": "m1",
                      "limit_per_5h": 100}],
        }
        base.update(over)
        return base

    _REAL_ASSUMPTIONS = catalog.assumptions()

    def run_audit(self, models, plans, providers=None, assumptions=None):
        """Run the audit against a synthetic catalog.

        Defaults are captured before patching, so the patched catalog cannot
        recurse into itself.
        """
        assumptions = assumptions if assumptions is not None else self._REAL_ASSUMPTIONS
        real = {
            "models": lambda: models,
            "model": lambda model_id: next(m for m in models if m["id"] == model_id),
            "plans": lambda: plans,
            "plan": lambda plan_id: next(p for p in plans if p["id"] == plan_id),
            "providers": lambda: providers if providers is not None else [],
            "assumptions": lambda: assumptions,
        }
        with mock.patch.multiple(catalog, **real):
            return audit.critical_warnings(as_of=date(2026, 12, 15))

    def test_model_without_scores_is_flagged(self):
        model = self.model(benchmark={"coding_index": None, "swe_verified": None,
                                      "terminal_bench": None,
                                      "cost_per_solved_usd": None,
                                      "evidence": "D", "basis": "", "notes": ""})
        warnings = self.run_audit([model], [self.plan()])
        self.assertEqual([w["kind"] for w in warnings], ["no-benchmark"])
        self.assertEqual(warnings[0]["model"], "Model One")
        self.assertIn("Plan One", warnings[0]["detail"])

    def test_model_without_prices_is_flagged(self):
        warnings = self.run_audit([self.model(prices_per_million={})],
                                  [self.plan()])
        self.assertEqual([w["kind"] for w in warnings], ["no-price"])

    def test_plan_without_allowance_is_flagged(self):
        # a variable-usage plan: no numeric allowance anywhere, and its
        # lineup model therefore has no rate limit either
        plan = self.plan(rows=[{"solution": "Plan One"}],
                         quota_basis="variable_usage")
        warnings = self.run_audit([self.model()], [plan])
        self.assertEqual({w["kind"] for w in warnings},
                         {"no-rate-limit", "no-model-rate-limit"})
        self.assertIn("Plan One", [w["plan"] for w in warnings])

    def test_plan_with_shared_allowance_covers_its_lineup(self):
        # one plan-level allowance (a shared credit pool) is a known rate
        # limit for every lineup model: no per-model warning
        plan = self.plan(rows=[{"solution": "Plan One", "model_id": "m1",
                                "limit_per_5h": 100}])
        warnings = self.run_audit([self.model()], [plan])
        self.assertEqual(warnings, [])

    def test_lineup_model_without_a_limit_is_flagged(self):
        plan = self.plan(lineup=["m1", "m2"],
                         row_model_ids=["m1", "m2"],
                         rows=[{"solution": "Plan One", "model_id": "m1",
                                "limit_per_5h": 100}])
        model2 = self.model(id="m2", name="Model Two")
        warnings = self.run_audit([self.model(), model2], [plan])
        # the plan is incomplete as a whole and m2 specifically lacks a limit
        self.assertEqual({w["kind"] for w in warnings},
                         {"no-rate-limit", "no-model-rate-limit"})
        self.assertEqual(
            [w["model"] for w in warnings if w["kind"] == "no-model-rate-limit"],
            ["Model Two"])

    def test_unpublished_lineup_is_flagged(self):
        plan = self.plan(lineup=[], row_model_ids=[],
                         rows=[{"solution": "Plan One", "limit_per_5h": 100}])
        warnings = self.run_audit([self.model()], [plan])
        self.assertEqual([w["kind"] for w in warnings], ["no-lineup"])

    def test_unknown_model_reference_is_flagged(self):
        plan = self.plan(lineup=["ghost"], row_model_ids=["ghost"],
                         rows=[{"solution": "Plan One", "model_id": "ghost",
                                "limit_per_5h": 100}])
        warnings = self.run_audit([], [plan])
        self.assertEqual([w["kind"] for w in warnings], ["unknown-model"])

    def test_over_budget_published_estimate_is_flagged_as_unit_mixing(self):
        """The OpenCode failure class: a provider counts requests on its own
        lighter token profile; at the benchmark profile the count costs more
        than the plan's own dollar budget, so it cannot be compared as-is."""
        plan = self.plan(
            quota_basis="published_model_estimate",
            rows=[{"solution": "Plan One", "model_id": "m1",
                   "limit_per_5h": 10, "limit_monthly": 100,
                   "usage_budget_usd": 1.0,
                   "worst_case_input_price_per_million": 100.0,
                   "worst_case_cached_price_per_million": 10.0,
                   "worst_case_output_price_per_million": 100.0,
                   "quota_basis": "published_model_estimate"}])
        warnings = self.run_audit([self.model()], [plan])
        self.assertEqual([w["kind"] for w in warnings], ["non-comparable-units"])

    def test_within_budget_published_estimate_passes_the_unit_check(self):
        plan = self.plan(
            quota_basis="published_model_estimate",
            rows=[{"solution": "Plan One", "model_id": "m1",
                   "limit_per_5h": 10, "limit_monthly": 100,
                   "usage_budget_usd": 100.0,
                   "worst_case_input_price_per_million": 0.001,
                   "worst_case_cached_price_per_million": 0.0001,
                   "worst_case_output_price_per_million": 0.001,
                   "quota_basis": "published_model_estimate"}])
        warnings = self.run_audit([self.model()], [plan])
        self.assertEqual(warnings, [])

    def test_stale_provider_is_flagged(self):
        providers = [{"id": "prov", "label": "Prov",
                      "source": "https://example.com",
                      "retrieved": "2026-01-01"}]
        warnings = self.run_audit([self.model()], [self.plan()],
                                  providers=providers)
        self.assertEqual([w["kind"] for w in warnings], ["stale-provider"])


if __name__ == "__main__":
    unittest.main()
