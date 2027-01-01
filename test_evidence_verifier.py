import unittest

from omnis.tools.evidence_verifier import EvidenceVerifier


class TestEvidenceVerifier(unittest.TestCase):

    def setUp(self):
        self.verifier = EvidenceVerifier(min_quote_chars=30)

        self.sources = [
            {
                "title": "TSMC Production Update",
                "url": "https://example.com/tsmc",
                "published_date": "2026-01-15",
                "publication_date_status": "available",
                "read_successfully": True,
                "content": (
                    "TSMC confirmed that N2 high-volume production "
                    "started in the fourth quarter of 2025 at its "
                    "manufacturing facilities in Taiwan."
                ),
                "snippet": "TSMC N2 production update.",
            },
            {
                "title": "NVIDIA Financial Report",
                "url": "https://example.com/nvidia",
                "published_date": "2026-11-12",
                "publication_date_status": "available",
                "read_successfully": True,
                "content": (
                    "NVIDIA financial results for FY2026. "
                    "Revenue was $215.9 billion. "
                    "Net income was $120.1 billion. "
                    "Gross margin was 71.1 percent."
                ),
                "snippet": "NVIDIA financial data.",
            },
            {
                "title": "Unread Source",
                "url": "https://example.com/unread",
                "published_date": None,
                "publication_date_status": "unknown",
                "read_successfully": False,
                "content": "",
                "snippet": "This page could not be read.",
            },
        ]

        self.registry = self.verifier.build_source_registry(
            self.sources
        )

    def test_valid_exact_quote(self):
        result = self.verifier.verify_claim(
            claim="TSMC started N2 production in Q4 2025.",
            evidence=[
                {
                    "source_id": "S1",
                    "quote": (
                        "N2 high-volume production started "
                        "in the fourth quarter of 2025"
                    ),
                }
            ],
            source_registry=self.registry,
        )

        self.assertTrue(result["verified"])

    def test_fabricated_quote_rejected(self):
        result = self.verifier.verify_claim(
            claim="TSMC achieved 90% yield.",
            evidence=[
                {
                    "source_id": "S1",
                    "quote": (
                        "TSMC achieved a 90% yield in "
                        "its advanced manufacturing process."
                    ),
                }
            ],
            source_registry=self.registry,
        )

        self.assertFalse(result["verified"])

    def test_unread_source_rejected(self):
        result = self.verifier.verify_claim(
            claim="A manufacturing milestone was confirmed.",
            evidence=[
                {
                    "source_id": "S3",
                    "quote": (
                        "This page could not be read, "
                        "but the milestone was confirmed."
                    ),
                }
            ],
            source_registry=self.registry,
        )

        self.assertFalse(result["verified"])

    def test_unknown_source_rejected(self):
        result = self.verifier.verify_claim(
            claim="A semiconductor claim.",
            evidence=[
                {
                    "source_id": "S99",
                    "quote": (
                        "This quotation refers to an unknown source."
                    ),
                }
            ],
            source_registry=self.registry,
        )

        self.assertFalse(result["verified"])

    def test_short_quote_rejected(self):
        result = self.verifier.verify_claim(
            claim="TSMC began production.",
            evidence=[
                {
                    "source_id": "S1",
                    "quote": "TSMC confirmed",
                }
            ],
            source_registry=self.registry,
        )

        self.assertFalse(result["verified"])

    def test_multiple_claims(self):
        claims = [
            {
                "claim": "TSMC started N2 production in Q4 2025.",
                "evidence": [
                    {
                        "source_id": "S1",
                        "quote": (
                            "N2 high-volume production started "
                            "in the fourth quarter of 2025"
                        ),
                    }
                ],
            },
            {
                "claim": "TSMC achieved a 90% yield.",
                "evidence": [
                    {
                        "source_id": "S1",
                        "quote": (
                            "TSMC achieved a 90% yield in "
                            "its advanced manufacturing process."
                        ),
                    }
                ],
            },
        ]

        report = self.verifier.verify_claims(
            claims,
            self.registry,
        )

        self.assertEqual(report["total_claims"], 2)
        self.assertEqual(report["verified_claims"], 1)
        self.assertEqual(report["unverified_claims"], 1)

    def test_financial_metrics_must_be_identified(self):
        table_quote = (
            "NVIDIA (FY2026) $215.9B +65% "
            "71.1% $120.1B"
        )

        test_registry = {
            "S2": {
                **self.registry["S2"],
                "content": table_quote,
            }
        }

        result = self.verifier.verify_claim(
            claim=(
                "NVIDIA reported revenue of $215.9 billion "
                "and net income of $120.1 billion."
            ),
            evidence=[
                {
                    "source_id": "S2",
                    "quote": table_quote,
                }
            ],
            source_registry=test_registry,
        )

        self.assertFalse(result["verified"])

        rejected = result["rejected_evidence"][0]

        self.assertIn("revenue", rejected["missing_metrics"])
        self.assertIn("net income", rejected["missing_metrics"])

    def test_labeled_financial_metrics_accepted(self):
        result = self.verifier.verify_claim(
            claim=(
                "NVIDIA reported revenue of $215.9 billion "
                "and net income of $120.1 billion."
            ),
            evidence=[
                {
                    "source_id": "S2",
                    "quote": (
                        "Revenue was $215.9 billion. "
                        "Net income was $120.1 billion."
                    ),
                }
            ],
            source_registry=self.registry,
        )

        self.assertTrue(result["verified"])

    def test_metric_synonym_accepted(self):
        synonym_quote = (
            "NVIDIA financial results for FY2026. "
            "Sales increased significantly during the year."
        )

        test_registry = {
            "S1": {
                **self.registry["S2"],
                "content": synonym_quote,
            }
        }

        result = self.verifier.verify_claim(
            claim="Revenue increased during the financial year.",
            evidence=[
                {
                    "source_id": "S1",
                    "quote": synonym_quote,
                }
            ],
            source_registry=test_registry,
        )

        self.assertTrue(result["verified"])

    def test_plural_revenue_label_accepted(self):
        plural_quote = (
            "Total semiconductor revenues reached "
            "$1.29 trillion during the financial year."
        )

        test_registry = {
            "S1": {
                **self.registry["S2"],
                "content": plural_quote,
            }
        }

        result = self.verifier.verify_claim(
            claim=(
                "Total semiconductor revenues reached "
                "$1.29 trillion."
            ),
            evidence=[
                {
                    "source_id": "S1",
                    "quote": plural_quote,
                }
            ],
            source_registry=test_registry,
        )

        self.assertTrue(result["verified"])

    def test_plural_revenue_metric_must_be_identified(self):
        quote = (
            "The company reported $20 billion "
            "during the financial year."
        )

        test_registry = {
            "S1": {
                **self.registry["S2"],
                "content": quote,
            }
        }

        result = self.verifier.verify_claim(
            claim=(
                "The company reported revenues of $20 billion."
            ),
            evidence=[
                {
                    "source_id": "S1",
                    "quote": quote,
                }
            ],
            source_registry=test_registry,
        )

        self.assertFalse(result["verified"])

        rejected = result["rejected_evidence"][0]

        self.assertIn("revenue", rejected["missing_metrics"])


if __name__ == "__main__":
    unittest.main(verbosity=2)