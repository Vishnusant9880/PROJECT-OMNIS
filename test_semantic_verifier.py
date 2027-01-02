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
        claim="TSMC started N2 production in Q4 2025.",
    ):
        if source_ids is None:
            source_ids = ["S1"]

        return json.dumps({
            "atomic_assertions": [{
                "claim": claim,
                "verdict": verdict,
                "claim_type": claim_type,
                "reason": reason,
                "claim_type_reason": (
                    "The source describes the nature of this assertion."
                ),
                "evidence_source_ids": source_ids,
            }]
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


    def test_compound_claim_is_insufficient_when_one_assertion_is_unsupported(self):
        compound_claim = (
            "DRAM vendors are increasing capital expenditure for new fabs, "
            "and tight supply will persist into 2028."
        )
        provider = FakeProvider(json.dumps({
            "atomic_assertions": [
                {
                    "claim": "DRAM vendors are increasing capital expenditure for new fabs.",
                    "verdict": "supported",
                    "claim_type": "observed_fact",
                    "reason": "The quotation states the capex increase.",
                    "claim_type_reason": "The source reports an action.",
                    "evidence_source_ids": ["S1"],
                },
                {
                    "claim": "Tight supply will persist into 2028.",
                    "verdict": "insufficient",
                    "claim_type": "forecast",
                    "reason": "The quotation does not establish this time horizon.",
                    "claim_type_reason": "This is a future projection.",
                    "evidence_source_ids": [],
                },
            ]
        }))
        verifier = SemanticClaimVerifier(provider)
        claim_result = dict(self.claim_result, claim=compound_claim)

        result = verifier.verify_claim(claim_result)

        self.assertEqual(result["verdict"], "insufficient")
        self.assertFalse(result["semantically_supported"])
        self.assertEqual(result["assertion_count"], 2)
        self.assertEqual(
            [item["verdict"] for item in result["atomic_assertions"]],
            ["supported", "insufficient"],
        )

    def test_compound_claim_is_supported_only_when_all_assertions_pass(self):
        compound_claim = (
            "TSMC started N2 production in Q4 2025 and entered high-volume production."
        )
        provider = FakeProvider(json.dumps({
            "atomic_assertions": [
                {
                    "claim": "TSMC started N2 production in Q4 2025.",
                    "verdict": "supported",
                    "claim_type": "observed_fact",
                    "reason": "The source states the start period.",
                    "claim_type_reason": "A past event is reported.",
                    "evidence_source_ids": ["S1"],
                },
                {
                    "claim": "TSMC entered high-volume production.",
                    "verdict": "supported",
                    "claim_type": "observed_fact",
                    "reason": "The quotation establishes production.",
                    "claim_type_reason": "A production milestone is reported.",
                    "evidence_source_ids": ["S1"],
                },
            ]
        }))
        verifier = SemanticClaimVerifier(provider)
        claim_result = dict(self.claim_result, claim=compound_claim)

        result = verifier.verify_claim(claim_result)

        self.assertEqual(result["verdict"], "supported")
        self.assertTrue(result["semantically_supported"])
        self.assertEqual(result["assertion_count"], 2)

    def test_legacy_single_verdict_schema_fails_closed(self):
        provider = FakeProvider(json.dumps({
            "verdict": "supported",
            "claim_type": "observed_fact",
            "reason": "Looks supported.",
            "claim_type_reason": "Past event.",
            "evidence_source_ids": ["S1"],
        }))
        verifier = SemanticClaimVerifier(provider)

        result = verifier.verify_claim(self.claim_result)

        self.assertEqual(result["verdict"], "insufficient")
        self.assertFalse(result["semantically_supported"])



if __name__ == "__main__":
    unittest.main(verbosity=2)