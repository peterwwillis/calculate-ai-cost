import unittest

from make_wizard import build_payload, family_of, plan_name_of


class WizardPayloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = build_payload()
        cls.plans = cls.payload["plans"]
        cls.family_ids = {f["id"] for f in cls.payload["families"]}

    def test_plan_names_are_unique(self):
        names = [plan["name"] for plan in self.plans]
        self.assertEqual(len(names), len(set(names)))

    def test_price_variants_merge_into_one_plan(self):
        # the master CSV spells the same plan both ways
        self.assertEqual(plan_name_of("ChatGPT Pro ($100)"), "ChatGPT Pro $100")
        self.assertEqual(plan_name_of("ChatGPT Pro $100 (GPT-5.4, 5x)"),
                         "ChatGPT Pro $100")
        self.assertNotIn("ChatGPT Pro ($100)", [p["name"] for p in self.plans])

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

    def test_family_of_covers_the_known_prefixes(self):
        self.assertEqual(family_of("Claude Opus 5.5")["id"], "claude")
        self.assertEqual(family_of("zai-org/GLM-4.7-Flash")["id"], "glm")
        self.assertEqual(family_of("openai/gpt-oss-120b")["id"], "openai")


if __name__ == "__main__":
    unittest.main()
