import unittest

from omnis.tools.source_quality import SourceQualityFilter


class TestSourceQualityFilter(unittest.TestCase):

    def setUp(self):
        self.filter = SourceQualityFilter(max_age_days=365)
        self.as_of_date = "2027-01-01"

    @staticmethod
    def make_substantive_content():
        """Generate sufficiently varied research text for testing."""

        paragraphs = [
            (
                "Semiconductor manufacturing capacity depends on "
                "advanced wafer fabrication, lithography, process "
                "control and reliable production yields."
            ),
            (
                "Artificial intelligence accelerators require "
                "high bandwidth memory, advanced packaging and "
                "efficient communication between compute dies."
            ),
            (
                "Foundries continue investing in research, equipment, "
                "new fabrication facilities and sophisticated "
                "manufacturing processes."
            ),
            (
                "Global supply chains connect chip designers, "
                "wafer manufacturers, equipment suppliers and "
                "semiconductor assembly companies."
            ),
            (
                "Customer demand, capital expenditure and technology "
                "development influence the economics of advanced "
                "semiconductor production."
            ),
        ]

        return " ".join(paragraphs)

    def make_source(self, published_date):
        return {
            "title": "Semiconductor Industry Report",
            "url": "https://example.com/report",
            "published_date": published_date,
            "read_successfully": True,
            "content": self.make_substantive_content(),
        }

    def test_recent_source_accepted(self):
        source = self.make_source("2026-06-15")

        result = self.filter.filter_sources(
            [source],
            "latest semiconductor developments",
            self.as_of_date,
        )

        self.assertEqual(result["eligible_count"], 1)
        self.assertEqual(result["excluded_count"], 0)

    def test_stale_source_rejected(self):
        source = self.make_source("2025-02-03")

        result = self.filter.filter_sources(
            [source],
            "latest semiconductor developments",
            self.as_of_date,
        )

        self.assertEqual(result["eligible_count"], 0)
        self.assertEqual(result["excluded_count"], 1)

    def test_unknown_date_rejected_for_latest_query(self):
        source = self.make_source(None)

        result = self.filter.filter_sources(
            [source],
            "latest AI chip developments",
            self.as_of_date,
        )

        self.assertEqual(result["eligible_count"], 0)

    def test_unknown_date_allowed_for_historical_query(self):
        source = self.make_source(None)

        result = self.filter.filter_sources(
            [source],
            "explain the history of semiconductor manufacturing",
            self.as_of_date,
        )

        self.assertEqual(result["eligible_count"], 1)

    def test_unreadable_source_rejected(self):
        source = self.make_source("2026-06-15")
        source["read_successfully"] = False

        result = self.filter.filter_sources(
            [source],
            "latest semiconductor developments",
            self.as_of_date,
        )

        self.assertEqual(result["eligible_count"], 0)

    def test_epoch_date_rejected(self):
        source = self.make_source("1970-01-01")

        result = self.filter.filter_sources(
            [source],
            "latest semiconductor developments",
            self.as_of_date,
        )

        self.assertEqual(result["eligible_count"], 0)

    def test_future_date_rejected(self):
        source = self.make_source("2030-01-01")

        result = self.filter.filter_sources(
            [source],
            "latest semiconductor developments",
            self.as_of_date,
        )

        self.assertEqual(result["eligible_count"], 0)

    def test_mixed_sources(self):
        sources = [
            self.make_source("2026-06-15"),
            self.make_source("2025-02-03"),
            self.make_source(None),
        ]

        result = self.filter.filter_sources(
            sources,
            "latest semiconductor developments",
            self.as_of_date,
        )

        self.assertEqual(result["eligible_count"], 1)
        self.assertEqual(result["excluded_count"], 2)

    def test_thin_content_rejected(self):
        source = self.make_source("2026-06-15")
        source["content"] = (
            "A semiconductor article with a title and a short caption."
        )

        result = self.filter.filter_sources(
            [source],
            "latest semiconductor developments",
            self.as_of_date,
        )

        self.assertEqual(result["eligible_count"], 0)

    def test_repetitive_content_rejected(self):
        source = self.make_source("2026-06-15")
        source["content"] = (
            "semiconductor " * 100
        )

        result = self.filter.filter_sources(
            [source],
            "latest semiconductor developments",
            self.as_of_date,
        )

        self.assertEqual(result["eligible_count"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)