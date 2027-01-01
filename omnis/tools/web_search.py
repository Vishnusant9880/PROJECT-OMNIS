
import time
import re
from datetime import datetime

from ddgs import DDGS


class WebSearchEngine:
    """Retrieves web search results with freshness awareness."""

    FRESHNESS_KEYWORDS = (
        "latest",
        "current",
        "currently",
        "recent",
        "recently",
        "today",
        "this week",
        "this month",
        "this year",
        "new developments",
        "breaking",
        "upcoming",
    )

    def __init__(
        self,
        max_results: int = 5,
        max_retries: int = 2,
    ):
        self.max_results = max_results
        self.max_retries = max_retries

    def _is_freshness_query(self, query: str) -> bool:
        """Determine whether a query requires recent information."""

        query_lower = query.lower()

        return any(
            keyword in query_lower
            for keyword in self.FRESHNESS_KEYWORDS
        )

    def _prepare_query(self, query: str, freshness_required: bool):
        """Add current-year context to freshness-related queries."""

        if not freshness_required:
            return query

        current_year = datetime.now().year
        previous_year = current_year - 1

        # Avoid repeatedly adding years already present.
        years = re.findall(r"\b20\d{2}\b", query)

        if (
            str(current_year) not in years
            and str(previous_year) not in years
        ):
            query = f"{query} {current_year} {previous_year}"

        return query

    def search(self, query: str) -> list[dict]:
        """Search the internet and return structured results."""

        if not isinstance(query, str):
            raise ValueError("Search query must be a string.")

        query = query.strip()

        if not query:
            raise ValueError("Search query cannot be empty.")

        freshness_required = self._is_freshness_query(query)

        prepared_query = self._prepare_query(
            query,
            freshness_required,
        )

        # Restrict freshness-related searches to the past year.
        time_filter = "y" if freshness_required else None

        last_error = None

        for attempt in range(self.max_retries + 1):

            try:
                with DDGS() as search_engine:

                    search_arguments = {
                        "query": prepared_query,
                        "max_results": self.max_results,
                    }

                    if time_filter is not None:
                        search_arguments["timelimit"] = time_filter

                    results = search_engine.text(
                        **search_arguments
                    )

                    structured_results = []

                    for result in results:

                        structured_results.append({
                            "title": result.get("title", ""),
                            "url": result.get("href", ""),
                            "snippet": result.get("body", ""),
                            "published_date": result.get("date"),
                        })

                    if not structured_results:
                        raise RuntimeError(
                            "Search returned no results."
                        )

                    print(
                        f"[OMNIS SEARCH] Query: {prepared_query}"
                    )

                    print(
                        "[OMNIS SEARCH] Freshness filter: "
                        f"{time_filter or 'None'}"
                    )

                    print(
                        "[OMNIS SEARCH] Results retrieved: "
                        f"{len(structured_results)}"
                    )

                    return structured_results

            except Exception as error:

                last_error = error

                print(
                    f"[OMNIS SEARCH] Attempt "
                    f"{attempt + 1}/{self.max_retries + 1} failed: "
                    f"{error}"
                )

                if attempt < self.max_retries:
                    time.sleep(1.5 * (attempt + 1))

        raise RuntimeError(
            f"Web search failed after "
            f"{self.max_retries + 1} attempts: {last_error}"
        ) from last_error
