import unittest

from omnis.core.claim_comparison import ClaimConflictDetector


class TestClaimConflictDetector(unittest.TestCase):

    def make_item(self, claim, source_id, quote=None):
        return {
            "claim": claim,
            "claim_type": "forecast",
            "evidence": [{
                "source_id": source_id,
                "quote": quote or claim,
            }],
        }

    def setUp(self):
        self.sources = {
            "S1": {
                "title": "TrendForce memory outlook",
                "url": "https://www.trendforce.com/report",
            },
            "S2": {
                "title": "IDC memory forecast",
                "url": "https://www.idc.com/report",
            },
        }

    def test_large_same_scope_forecast_difference_is_flagged(self):
        claims = [
            self.make_item(
                "Global memory revenue is forecast to exceed $1.6 trillion in 2027.",
                "S1",
            ),
            self.make_item(
                "Global memory revenue is projected at $790.4 billion in 2027.",
                "S2",
            ),
        ]
        report = ClaimConflictDetector.analyze(claims, self.sources)

        self.assertEqual(report["divergent_count"], 1)
        pair = report["comparisons"][0]
        self.assertEqual(pair["status"], "divergent")
        self.assertEqual(pair["metric"], "memory_revenue")
        self.assertEqual(pair["year"], "2027")
        self.assertEqual(pair["scope"], "global")

    def test_values_within_tolerance_are_not_flagged_as_divergent(self):
        claims = [
            self.make_item("Global memory revenue is forecast at $1.0 trillion in 2027.", "S1"),
            self.make_item("Global memory revenue is forecast at $950 billion in 2027.", "S2"),
        ]
        report = ClaimConflictDetector.analyze(claims, self.sources)

        self.assertEqual(report["divergent_count"], 0)
        self.assertEqual(report["comparisons"][0]["status"], "aligned_within_tolerance")

    def test_different_geographic_scopes_are_incomparable(self):
        claims = [
            self.make_item("Global memory revenue is forecast at $1.0 trillion in 2027.", "S1"),
            self.make_item("United States memory revenue is forecast at $500 billion in 2027.", "S2"),
        ]
        report = ClaimConflictDetector.analyze(claims, self.sources)

        self.assertEqual(report["divergent_count"], 0)
        self.assertEqual(report["comparisons"][0]["status"], "incomparable")
        self.assertIn("geographic scope differs", report["comparisons"][0]["reasons"][0])

    def test_different_metrics_are_not_compared(self):
        claims = [
            self.make_item("Global memory revenue is forecast at $1.0 trillion in 2027.", "S1"),
            self.make_item("Global DRAM revenue is forecast at $500 billion in 2027.", "S2"),
        ]
        report = ClaimConflictDetector.analyze(claims, self.sources)

        self.assertEqual(report["comparisons"], [])
        self.assertEqual(report["divergent_count"], 0)

    def test_iso_currency_and_symbol_only_currency_are_not_mixed(self):
        claims = [
            self.make_item("Global memory revenue is forecast at USD 1.0 trillion in 2027.", "S1"),
            self.make_item("Global memory revenue is forecast at $500 billion in 2027.", "S2"),
        ]
        report = ClaimConflictDetector.analyze(claims, self.sources)

        self.assertEqual(report["comparisons"][0]["status"], "incomparable")
        self.assertTrue(any("currency" in reason for reason in report["comparisons"][0]["reasons"]))

    def test_missing_scope_is_not_assumed_to_be_global(self):
        claims = [
            self.make_item("Memory revenue is forecast at $1.0 trillion in 2027.", "S1"),
            self.make_item("Memory revenue is forecast at $500 billion in 2027.", "S2"),
        ]
        report = ClaimConflictDetector.analyze(claims, self.sources)

        self.assertEqual(report["divergent_count"], 0)
        self.assertEqual(report["comparisons"][0]["status"], "incomparable")

    def test_same_publisher_domain_is_not_treated_as_independent(self):
        sources = dict(self.sources)
        sources["S2"] = {
            "title": "TrendForce second article",
            "url": "https://www.trendforce.com/another-report",
        }
        claims = [
            self.make_item("Global memory revenue is forecast at $1.0 trillion in 2027.", "S1"),
            self.make_item("Global memory revenue is forecast at $500 billion in 2027.", "S2"),
        ]
        report = ClaimConflictDetector.analyze(claims, sources)

        self.assertEqual(report["comparisons"], [])
        self.assertTrue(any("same publisher domain" in reason for reason in report["unresolved"][0]["reasons"]))

    def test_missing_independent_pair_does_not_claim_no_conflicts(self):
        claims = [
            self.make_item("Global memory revenue is forecast at $1.0 trillion in 2027.", "S1"),
        ]
        report = ClaimConflictDetector.analyze(claims, self.sources)
        text = "\n".join(ClaimConflictDetector.format_report(report))

        self.assertIn("Insufficient comparable independent forecast pairs", text)
        self.assertIn("not evidence that no conflicting forecasts exist", text)

    def test_lower_bound_well_above_exact_forecast_is_flagged(self):
        claims = [
            self.make_item("Global memory revenue is forecast to exceed $1.6 trillion in 2027.", "S1"),
            self.make_item("Global memory revenue is projected at $790.4 billion in 2027.", "S2"),
        ]
        report = ClaimConflictDetector.analyze(claims, self.sources)

        self.assertEqual(report["comparisons"][0]["status"], "divergent")
        self.assertTrue(report["comparisons"][0]["left"]["amount"]["lower_bound"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
