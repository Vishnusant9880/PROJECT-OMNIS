import unittest
from datetime import datetime

from omnis.tools.web_search import WebSearchEngine


class TestSearchFreshness(unittest.TestCase):

    def setUp(self):
        self.engine = WebSearchEngine()

        self.current_year = datetime.now().year
        self.previous_year = self.current_year - 1

    def test_stale_years_removed(self):

        stale_year_1 = self.current_year - 3
        stale_year_2 = self.current_year - 2

        query = (
            "latest semiconductor developments "
            f"{stale_year_1} {stale_year_2} AI chips"
        )

        result = self.engine._prepare_query(query, True)

        years = [
            int(year)
            for year in __import__("re").findall(
                r"\b20\d{2}\b",
                result,
            )
        ]

        self.assertNotIn(stale_year_1, years)
        self.assertNotIn(stale_year_2, years)

    def test_current_and_previous_year_added(self):

        result = self.engine._prepare_query(
            "latest semiconductor developments",
            True,
        )

        self.assertIn(str(self.current_year), result)
        self.assertIn(str(self.previous_year), result)

    def test_explicit_historical_range_preserved(self):

        result = self.engine._prepare_query(
            "latest semiconductor developments since 2020",
            True,
        )

        self.assertIn("2020", result)
        self.assertIn(str(self.current_year), result)

    def test_non_freshness_query_unchanged(self):

        query = "semiconductor developments 2024 2025"

        result = self.engine._prepare_query(
            query,
            False,
        )

        self.assertEqual(result, query)

    def test_freshness_detection(self):

        self.assertTrue(
            self.engine._is_freshness_query(
                "latest AI chip developments"
            )
        )

        self.assertFalse(
            self.engine._is_freshness_query(
                "explain how FinFET transistors work"
            )
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)