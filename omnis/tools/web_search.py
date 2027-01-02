
from ddgs import DDGS


class WebSearchEngine:
    """Retrieves web search results for PROJECT OMNIS."""

    def __init__(self, max_results: int = 5):
        self.max_results = max_results

    def search(self, query: str) -> list[dict]:
        """Search the internet and return structured results."""

        query = query.strip()

        if not query:
            raise ValueError("Search query cannot be empty.")

        try:
            with DDGS() as search_engine:
                results = search_engine.text(
                    query,
                    max_results=self.max_results,
                )

                return [
                    {
                        "title": result.get("title", ""),
                        "url": result.get("href", ""),
                        "snippet": result.get("body", ""),
                    }
                    for result in results
                ]

        except Exception as error:
            raise RuntimeError(
                f"Web search failed: {error}"
            ) from error
