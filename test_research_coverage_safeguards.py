import unittest

from omnis.core.research_coverage import ResearchCoverage


class ResearchCoverageSafeguardTests(unittest.TestCase):
    def _coverage(self, urls):
        coverage = ResearchCoverage({
            "goal": "Assess semiconductor market outlook",
            "queries": ["semiconductor market outlook"],
            "subquestions": [],
        })
        sources = [
            {"url": url, "read_successfully": True}
            for url in urls
        ]
        coverage.record_result(
            "semiconductor market outlook",
            {"success": True, "result": {"sources": sources}},
        )
        registry = {
            f"S{index + 1}": {"url": url}
            for index, url in enumerate(urls)
        }
        return coverage, registry

    def test_missing_semantic_source_attribution_does_not_get_credit(self):
        urls = ["https://one.example.com/a", "https://two.example.net/b"]
        coverage, registry = self._coverage(urls)
        quotes = {
            "results": [{
                "verified": True,
                "valid_evidence": [{"source_id": "S1"}],
                "rejected_evidence": [{"source_id": "S2"}],
            }]
        }
        semantic = {"results": [{"verdict": "supported"}]}
        report = coverage.build_report(registry, quotes, semantic)
        self.assertEqual(report[0]["supported_claims"], 0)
        self.assertEqual(report[0]["coverage_assessment"], "Insufficient")

    def test_rejected_quote_source_cannot_be_semantic_support(self):
        urls = ["https://one.example.com/a", "https://two.example.net/b"]
        coverage, registry = self._coverage(urls)
        quotes = {
            "results": [{
                "verified": True,
                "valid_evidence": [{"source_id": "S1"}],
                "rejected_evidence": [{"source_id": "S2"}],
            }]
        }
        semantic = {
            "results": [{
                "verdict": "supported",
                "evidence_source_ids": ["S2"],
            }]
        }
        report = coverage.build_report(registry, quotes, semantic)
        self.assertEqual(report[0]["supported_claims"], 0)

    def test_two_domains_and_explicit_verified_attribution_meet_threshold(self):
        urls = ["https://one.example.com/a", "https://two.example.net/b"]
        coverage, registry = self._coverage(urls)
        quotes = {
            "results": [{
                "verified": True,
                "valid_evidence": [
                    {"source_id": "S1"}, {"source_id": "S2"}
                ],
                "rejected_evidence": [],
            }]
        }
        semantic = {
            "results": [{
                "verdict": "supported",
                "evidence_source_ids": ["S1", "S2"],
            }]
        }
        report = coverage.build_report(registry, quotes, semantic)
        self.assertEqual(report[0]["distinct_source_domains"], 2)
        self.assertEqual(report[0]["supported_claims"], 1)
        self.assertTrue(report[0]["coverage_threshold_met"])
        self.assertEqual(report[0]["coverage_assessment"], "Adequate")

    def test_one_domain_with_supported_claim_is_partial(self):
        urls = [
            "https://www.example.com/a",
            "https://example.com/b",
        ]
        coverage, registry = self._coverage(urls)
        quotes = {
            "results": [{
                "verified": True,
                "valid_evidence": [
                    {"source_id": "S1"}, {"source_id": "S2"}
                ],
                "rejected_evidence": [],
            }]
        }
        semantic = {
            "results": [{
                "verdict": "supported",
                "evidence_source_ids": ["S1", "S2"],
            }]
        }
        report = coverage.build_report(registry, quotes, semantic)
        self.assertEqual(report[0]["distinct_source_domains"], 1)
        self.assertEqual(report[0]["coverage_assessment"], "Partial")

    def test_report_disclaims_independence_and_consensus(self):
        coverage, registry = self._coverage(["https://one.example.com/a"])
        report = coverage.build_report(registry)
        formatted = coverage.format_report(report)
        self.assertIn("do not establish independent ownership", formatted)
        self.assertIn("or consensus", formatted)
        self.assertIn("Overall evidence coverage: INSUFFICIENT", formatted)

    def test_adaptive_research_does_not_change_planned_topic_denominator(self):
        coverage, registry = self._coverage([
            "https://one.example.com/a", "https://two.example.net/b"
        ])
        coverage.record_result(
            "additional dynamically requested query",
            {"success": True, "result": {"sources": [
                {"url": "https://adaptive.example.org/c", "read_successfully": True}
            ]}},
        )
        report = coverage.build_report(registry)
        self.assertEqual(len(report), 2)
        formatted = coverage.format_report(report)
        self.assertIn("0/1 planned topics met", formatted)


if __name__ == "__main__":
    unittest.main()
