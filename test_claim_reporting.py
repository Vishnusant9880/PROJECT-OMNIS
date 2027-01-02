import unittest

from omnis.core.tool_loop import ToolLoop


class TestClaimReporting(unittest.TestCase):

    def setUp(self):

        self.source_registry = {
            "S1": {
                "title": "Semiconductor Outlook",
                "url": "https://example.com/report",
                "published_date": "2026-12-10",
                "publication_date_status": "available",
                "quality_status": "verified_recent",
                "source_age_days": 22,
            }
        }

        self.quotation_report = {
            "total_claims": 3,
            "verified_claims": 3,
            "results": [
                {
                    "claim": (
                        "Chip sales are projected to grow in 2027."
                    ),
                    "valid_evidence": [
                        {
                            "source_id": "S1",
                            "quote": (
                                "Chip sales are projected to grow "
                                "during 2027."
                            ),
                        }
                    ],
                },
                {
                    "claim": (
                        "Chip sales increased during 2026."
                    ),
                    "valid_evidence": [
                        {
                            "source_id": "S1",
                            "quote": (
                                "Chip sales increased during 2026."
                            ),
                        }
                    ],
                },
                {
                    "claim": "A fabricated claim.",
                    "valid_evidence": [
                        {
                            "source_id": "S1",
                            "quote": "A fabricated quotation.",
                        }
                    ],
                },
            ],
        }

        self.semantic_report = {
            "supported_claims": 2,
            "results": [
                {
                    "verdict": "supported",
                    "claim_type": "forecast",
                    "claim_type_reason": "The source describes a projection.",
                    "reason": "The quotation supports the claim.",
                    "evidence_source_ids": ["S1"],
                },
                {
                    "verdict": "supported",
                    "claim_type": "observed_fact",
                    "claim_type_reason": "The source describes a past result.",
                    "reason": "The quotation supports the claim.",
                    "evidence_source_ids": ["S1"],
                },
                {
                    "verdict": "insufficient",
                    "claim_type": "unknown",
                    "claim_type_reason": "Insufficient evidence.",
                    "reason": "The quotation does not support the claim.",
                    "evidence_source_ids": [],
                },
            ],
        }

        self.quality_report = {
            "eligible_count": 1,
            "excluded_count": 0,
        }

    def format_report(self, as_of_date="2027-01-01"):

        return ToolLoop._format_verified_answer(
            question="Latest semiconductor developments",
            as_of_date=as_of_date,
            quotation_report=self.quotation_report,
            semantic_report=self.semantic_report,
            source_registry=self.source_registry,
            quality_report=self.quality_report,
        )

    def test_counts_only_accepted_claims(self):

        report = self.format_report()

        self.assertIn(
            "- Semantically supported claims: 2",
            report,
        )

        self.assertIn(
            "- Claims not accepted: 1",
            report,
        )

        self.assertIn(
            "- Observed fact: 1",
            report,
        )

        self.assertIn(
            "- Forecast / projection: 1",
            report,
        )

        self.assertNotIn(
            "- Unclassified: 1",
            report,
        )


    def test_insufficient_semantic_verdict_is_never_published(self):
        # Simulate a model returning an insufficient verdict but still
        # attaching a valid source ID. This must not become a finding.
        self.semantic_report["results"][2]["evidence_source_ids"] = ["S1"]

        report = self.format_report()

        self.assertNotIn("A fabricated claim.", report)
        self.assertIn("- Semantically supported claims: 2", report)

    def test_atomic_assertions_are_rendered_for_compound_finding(self):
        self.semantic_report["results"][0]["atomic_assertions"] = [
            {
                "claim": "Chip sales increased during 2026.",
                "verdict": "supported",
                "reason": "The quotation states the reported increase.",
                "evidence_source_ids": ["S1"],
            },
            {
                "claim": "Chip sales are projected to grow during 2027.",
                "verdict": "supported",
                "reason": "The quotation states the projection.",
                "evidence_source_ids": ["S1"],
            },
        ]

        report = self.format_report()

        self.assertIn("Atomic assertion checks", report)
        self.assertIn("Chip sales increased during 2026.", report)
        self.assertIn(
            "Chip sales are projected to grow during 2027.",
            report,
        )

    def test_historical_forecast_is_not_presented_as_actual(self):

        report = self.format_report()

        self.assertIn(
            "The cited source does not establish whether "
            "the forecast was realised.",
            report,
        )

    def test_future_forecast_is_identified(self):

        note = ToolLoop._forecast_temporal_note(
            "Chip sales are projected to grow in 2028.",
            "2027-01-01",
        )

        self.assertIn("future forecast", note.lower())
        self.assertIn("2028", note)

    def test_current_year_forecast_is_identified(self):

        note = ToolLoop._forecast_temporal_note(
            "Chip sales are projected to grow in 2027.",
            "2027-01-01",
        )

        self.assertIn("forecast", note.lower())
        self.assertIn("does not establish the final outcome", note)

    def test_forecast_without_year_is_not_overstated(self):

        note = ToolLoop._forecast_temporal_note(
            "Chip demand is expected to increase.",
            "2027-01-01",
        )

        self.assertIn("does not establish the outcome", note)


if __name__ == "__main__":
    unittest.main(verbosity=2)