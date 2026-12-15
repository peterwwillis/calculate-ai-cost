"""The picker displays capacity in tokens per month, never requests.

"Requests" hid the 61,000-token profile behind an integer, and comparing a
provider's own lighter request profile against benchmark-derived request
counts was the original ranking failure. The payload stays in benchmark
requests (that is the comparable unit); the presentation multiplies by the
profile so the reader sees tokens - a unit every provider publishes.
"""

import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_JS = os.path.join(ROOT, "wizard", "app.js")


class TokenDisplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(APP_JS, encoding="utf-8") as handle:
            cls.source = handle.read()

    def test_tokens_helper_exists_and_formats_compactly(self):
        match = re.search(r"function tokens\(n\) \{([\s\S]*?)\n  \}", self.source)
        self.assertIsNotNone(match, "tokens() helper missing from app.js")
        body = match.group(1)
        self.assertIn("1e9", body, "tokens() must handle billions")
        self.assertIn("1e6", body, "tokens() must handle millions")

    def test_no_display_says_requests_per_month(self):
        display = self.source
        for pattern in ("+ ' requests/mo'", "+ ' requests a month'",
                        "fmtInt(row.capacity) + ' requests/mo'",
                        "'requests per $1'", "requests per month'", "(requests per month)"):
            self.assertNotIn(pattern, display,
                             f"picker must not display in requests: {pattern!r}")

    def test_metric_labels_speak_in_tokens(self):
        self.assertIn("value: 'tokens per $1'", self.source)
        self.assertIn("capacity: 'tokens per month'", self.source)
        self.assertNotIn("value: 'requests per $1'", self.source)

    def test_value_metric_is_multiplied_by_the_request_profile(self):
        """A 'tokens per $1' card whose number is raw requests was the
        half-fix this rule exists for: value and capacity are request
        counts, so every display of them multiplies by the profile."""
        count = self.source.count("* DATA.benchmarkRequestTokens")
        self.assertGreaterEqual(count, 3,
            f"expected the value metric converted in metricsHtml, fmtMetric "
            f"and bareMetric; found {count}")
        self.assertIn(
            "tokens(row.value * DATA.benchmarkRequestTokens)", self.source)


if __name__ == "__main__":
    unittest.main()
