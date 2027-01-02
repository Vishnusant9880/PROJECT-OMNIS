import json
import unittest

from omnis.core.tool_loop import ToolLoop
from omnis.tools.semantic_verifier import SemanticClaimVerifier


class ForecastProvider:
    def __init__(self):
        self.messages = None

    def chat(self, messages):
        self.messages = messages
        return json.dumps({
            "atomic_assertions": [{
                "claim": (
                    "TrendForce forecasts that AI will remain the "
                    "primary driver of memory demand in 2027."
                ),
                "verdict": "supported",
                "claim_type": "forecast",
                "reason": (
                    "The quotation expresses the prediction attributed "
                    "to the source."
                ),
                "claim_type_reason": (
                    "The source presents a future market prediction."
                ),
                "evidence_source_ids": ["S1"],
            }]
        })


class TestForecastAttribution(unittest.TestCase):
    def setUp(self):
        self.claim = (
            "TrendForce forecasts that AI will remain the primary "
            "driver of memory demand in 2027."
        )
        self.evidence = {
            "source_id": "S1",
            "quote": (
                "AI will remain the primary driver of memory demand in 2027."
            ),
            "title": "Diverging Memory Market Outlook in 2027 - TrendForce",
            "published_date": "2026-07-30",
            "publication_date_status": "available",
        }

    def verify_forecast(self):
        provider = ForecastProvider()
        verifier = SemanticClaimVerifier(provider)
        result = verifier.verify_claim({
            "claim": self.claim,
            "verified": True,
            "valid_evidence": [self.evidence],
        })
        return provider, result

    def test_forecast_attribution_is_distinguished_in_prompt(self):
        provider, result = self.verify_forecast()
        self.assertEqual(result["verdict"], "supported")
        self.assertEqual(result["claim_type"], "forecast")

        system_prompt = provider.messages[0]["content"]
        self.assertIn(
            "FORECAST ATTRIBUTION VS. REALISED OUTCOME",
            system_prompt,
        )
        self.assertIn(
            "Do not demand measured data proving",
            system_prompt,
        )
        self.assertIn(
            "A forecast quotation alone is",
            system_prompt,
        )

    def test_report_discloses_forecast_verification_boundary(self):
        _, semantic_result = self.verify_forecast()
        quotation_report = {
            "total_claims": 1,
            "verified_claims": 1,
            "results": [{
                "claim": self.claim,
                "verified": True,
                "valid_evidence": [self.evidence],
            }],
        }
        semantic_report = {"results": [semantic_result]}
        source_registry = {
            "S1": {
                "title": self.evidence["title"],
                "url": "https://example.com/trendforce-memory-outlook",
                "published_date": "2026-07-30",
            }
        }
        quality_report = {"eligible_count": 1, "excluded_count": 0}

        report = ToolLoop._format_verified_answer(
            question="What is the 2027 memory demand outlook?",
            as_of_date="2027-01-02",
            quotation_report=quotation_report,
            semantic_report=semantic_report,
            source_registry=source_registry,
            quality_report=quality_report,
        )

        self.assertIn("Forecast verification boundary", report)
        self.assertIn(
            "supports that the source made this forecast",
            report,
        )
        self.assertIn(
            "does not verify whether the predicted outcome",
            report,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
