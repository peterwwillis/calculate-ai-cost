import unittest

from make_wizard import build_payload, family_of


class WizardPayloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = build_payload()
        cls.plans = cls.payload["plans"]
        cls.family_ids = {f["id"] for f in cls.payload["families"]}

    def test_plan_names_are_unique(self):
        names = [plan["name"] for plan in self.plans]
        self.assertEqual(len(names), len(set(names)))

    def test_price_variants_stay_separate_plans(self):
        # $100 and $200 Pro are different products, not one plan
        names = [p["name"] for p in self.plans]
        self.assertIn("ChatGPT Pro $100", names)
        self.assertIn("ChatGPT Pro $200", names)
        self.assertIn("GitHub Copilot Pro", names)
        self.assertIn("GitHub Copilot Pro+", names)

    def test_model_families_are_in_the_catalog(self):
        for plan in self.plans:
            for model in plan["models"]:
                self.assertIn(model["family"], self.family_ids, model["name"])

    def test_capacity_values_are_positive_or_absent(self):
        for plan in self.plans:
            if plan["capacity"] is not None:
                self.assertGreater(plan["capacity"], 0, plan["name"])
            for model in plan["models"]:
                if model["capacity"] is not None:
                    self.assertGreater(model["capacity"], 0, model["name"])

    def test_unknown_lineup_plans_keep_no_invented_models(self):
        for plan in self.plans:
            if not plan["models"]:
                self.assertIsNone(plan["strength"], plan["name"])
                self.assertTrue(plan["lineupPartial"], plan["name"])

    def test_flash_models_are_strong_and_scored(self):
        """The checkbox says "strong flash model", so a cheap weak model must not
        count. Hy4 (index 60.7, no SWE-bench, capable tier) is the case that
        made this explicit."""
        for plan in self.plans:
            for model in plan["models"]:
                if not model["flash"]:
                    continue
                self.assertIn(model["tier"], ("strong", "frontier"), model["name"])
                self.assertTrue(model["scored"], model["name"])

    def test_model_catalog_covers_every_offered_model(self):
        offered = set()
        for plan in self.plans:
            for model in plan["models"]:
                offered.add(model["name"])
        catalogued = {model["name"] for model in self.payload["models"]}
        self.assertEqual(offered, catalogued)

    def test_model_catalog_counts_plans(self):
        for entry in self.payload["models"]:
            expected = sum(1 for plan in self.plans
                           for model in plan["models"]
                           if model["name"] == entry["name"])
            self.assertEqual(entry["plans"], expected, entry["name"])
            self.assertGreater(entry["plans"], 0, entry["name"])

    def test_plans_carry_their_free_models(self):
        """The wizard payload must not drop plans.json lineup_uncounted:
        OpenCode Go includes four free models that the free filter needs."""
        opencode = next(p for p in self.plans if p["name"] == "OpenCode Go")
        self.assertEqual(opencode["freeModels"], [
            "Beam Contributor", "Iceman Contributor Free",
            "Muse Ember 1.1 Free", "SubQ Savant 1.4 Free"])
        self.assertTrue(opencode["hasFreeModels"])
        for plan in self.plans:
            if plan["name"] != "OpenCode Go":
                self.assertEqual(plan["freeModels"], [], plan["name"])
                self.assertFalse(plan["hasFreeModels"], plan["name"])

    def test_family_of_covers_the_known_prefixes(self):
        self.assertEqual(family_of("Claude Opus 5.5")["id"], "claude")
        self.assertEqual(family_of("zai-org/GLM-4.7-Flash")["id"], "glm")
        self.assertEqual(family_of("openai/gpt-oss-120b")["id"], "openai")

    # ---- benchmark categories ---------------------------------------

    def test_categories_and_generic_are_in_the_payload(self):
        categories = self.payload["categories"]
        self.assertEqual([c["id"] for c in categories],
                         ["coding", "reasoning", "math", "knowledge", "agentic"])
        generic = self.payload["generic"]
        self.assertEqual(generic["id"], "overall")
        for entry in categories + [generic]:
            self.assertTrue(entry["label"], entry["id"])
            self.assertTrue(entry["legend"], entry["id"])
            for tier in ("frontier", "strong", "capable"):
                self.assertIn(tier, entry["floors"], entry["id"])
        # the coding rule keeps its three measures in the legend
        coding = categories[0]
        self.assertIn("SWE-bench Verified", coding["legend"])
        self.assertIn("Terminal-Bench", coding["legend"])

    def test_every_model_carries_scores_and_tiers_per_category(self):
        ids = [c["id"] for c in self.payload["categories"]]
        ids.append(self.payload["generic"]["id"])
        for model in self.payload["models"]:
            for category_id in ids:
                self.assertIn(category_id, model["scores"], model["name"])
                self.assertIn(category_id, model["tiers"], model["name"])
            for tier in model["tiers"].values():
                self.assertIn(tier, ("frontier", "strong", "capable",
                                     "budget", "unranked"), model["name"])

    def test_plan_models_match_the_model_catalog_scores(self):
        catalogued = {m["name"]: m for m in self.payload["models"]}
        for plan in self.plans:
            for model in plan["models"]:
                self.assertEqual(model["scores"], catalogued[model["name"]]["scores"],
                                 model["name"])

    def test_some_models_are_scored_in_every_category(self):
        for category_id in ("coding", "reasoning", "math", "knowledge",
                            "agentic", "overall"):
            scored = [m for m in self.payload["models"]
                      if m["scores"].get(category_id) is not None]
            self.assertGreater(len(scored), 20, category_id)

    def test_payload_carries_the_score_scale_and_standard_scores(self):
        scale = self.payload["scale"]
        self.assertEqual(scale["mean"], 50)
        self.assertEqual(scale["step"], 15)
        ids = [c["id"] for c in self.payload["categories"]]
        for model in self.payload["models"]:
            for category_id in ids:
                if model["scores"][category_id] is None:
                    self.assertNotIn(category_id, model["z"], model["name"])
                else:
                    self.assertIn(category_id, model["z"], model["name"])
        for plan in self.plans:
            for model in plan["models"]:
                self.assertIn("z", model, model["name"])


if __name__ == "__main__":
    unittest.main()
