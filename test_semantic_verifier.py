import json
import unittest

from omnis.tools.semantic_verifier import SemanticClaimVerifier


class FakeProvider:
    """Simulates local Qwen responses for isolated testing."""

    def __init__(self, response):
        self.response = response
        self.calls = 0
        self.messages = None

    def chat(self, messages):
        self.calls += 1
        self.messages = messages
        return self.response


class TestSemanticClaimVerifier(unittest.TestCase):

    def setUp(self):
        self.claim_result = {
            "verified": True,
            "claim": "TSMC started N2 production in Q4 2025.",
            "valid_evidence": [
                {
                    "source_id": "S1",
                    "quote": (
                        "N2 high-volume production started "
                        "in the fourth quarter of 2025."
                    ),
                    "title": "TSMC Production Update",
                    "url": "https://example.com/tsmc",
                    "published_date": "2026-01-15",
                    "publication_date_status": "available",
                }
            ],
        }

    @staticmethod
    def response(
        verdict="supported",
        claim_type="observed_fact",
        reason="The evidence directly supports the claim.",
        source_ids=None,
    ):
        if source_ids is None:
            source_ids = ["S1"]

        return json.dumps({
            "verdict": verdict,
            "claim_type": claim_type,
            "reason": reason,
            "claim_type_reason": (
                "The source describes an event that already occurred."
            ),
            "evidence_source_ids": source_ids,
        })

    def test_supported_observed_fact(self):
        provider = FakeProvider(self.response())
        verifier = SemanticClaimVerifier(provider)

        result = verifier.verify_claim(self.claim_result)

        self.assertEqual(result["verdict"], "supported")
        self.assertTrue(result["semantically_supported"])
        self.assertEqual(result["claim_type"], "observed_fact")

    def test_contradicted_claim(self):
        provider = FakeProvider(
            self.response(
                verdict="contradicted",
                reason="The evidence gives a different production date.",
            )
        )

        verifier = SemanticClaimVerifier(provider)
        result = verifier.verify_claim(self.claim_result)

        self.assertEqual(result["verdict"], "contradicted")
        self.assertFalse(result["semantically_supported"])

    def test_insufficient_evidence(self):
        provider = FakeProvider(
            self.response(
                verdict="insufficient",
                reason="The evidence does not establish the claim.",
            )
        )

        verifier = SemanticClaimVerifier(provider)
        result = verifier.verify_claim(self.claim_result)

        self.assertEqual(result["verdict"], "insufficient")

    def test_forecast_classification(self):
        provider = FakeProvider(
            self.response(
                claim_type="forecast",
                reason="The source supports the stated projection.",
            )
        )

        verifier = SemanticClaimVerifier(provider)
        result = verifier.verify_claim(self.claim_result)

        self.assertEqual(result["verdict"], "supported")
        self.assertEqual(result["claim_type"], "forecast")

    def test_unknown_source_identifier_rejected(self):
        provider = FakeProvider(
            self.response(source_ids=["S99"])
        )

        verifier = SemanticClaimVerifier(provider)
        result = verifier.verify_claim(self.claim_result)

        self.assertEqual(result["verdict"], "insufficient")
        self.assertFalse(result["semantically_supported"])

    def test_invalid_claim_type_fails_closed(self):
        provider = FakeProvider(
            self.response(claim_type="confirmed_fact")
        )

        verifier = SemanticClaimVerifier(provider)
        result = verifier.verify_claim(self.claim_result)

        self.assertEqual(result["verdict"], "insufficient")
        self.assertEqual(result["claim_type"], "unknown")

    def test_invalid_json_fails_closed(self):
        provider = FakeProvider(
            "This claim is definitely correct."
        )

        verifier = SemanticClaimVerifier(provider)
        result = verifier.verify_claim(self.claim_result)

        self.assertEqual(result["verdict"], "insufficient")

    def test_unverified_quote_skips_model(self):
        provider = FakeProvider(self.response())
        verifier = SemanticClaimVerifier(provider)

        invalid_claim = {
            "verified": False,
            "claim": "TSMC achieved a 90% yield.",
            "valid_evidence": [],
        }

        result = verifier.verify_claim(invalid_claim)

        self.assertEqual(result["verdict"], "insufficient")
        self.assertEqual(provider.calls, 0)

    def test_multiple_claims_and_type_counts(self):
        provider = FakeProvider(self.response())
        verifier = SemanticClaimVerifier(provider)

        report = verifier.verify_claims([
            self.claim_result,
            self.claim_result,
        ])

        self.assertEqual(report["total_claims"], 2)
        self.assertEqual(report["supported_claims"], 2)
        self.assertEqual(report["claim_type_counts"]["observed_fact"], 2)
        self.assertEqual(provider.calls, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)