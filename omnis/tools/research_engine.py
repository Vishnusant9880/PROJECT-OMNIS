
from omnis.tools.web_search import WebSearchEngine
from omnis.tools.web_reader import WebPageReader


class ResearchEngine:
    """Coordinates web searching and webpage reading."""

    def __init__(
        self,
        max_results: int = 5,
        max_pages: int = 3,
    ):
        self.search_engine = WebSearchEngine(
            max_results=max_results
        )

        self.reader = WebPageReader()

        self.max_pages = max_pages

    def research(self, query: str) -> dict:
        """Search the web and read selected results."""

        query = query.strip()

        if not query:
            raise ValueError("Research query cannot be empty.")

        search_results = self.search_engine.search(query)

        research_sources = []

        for result in search_results[:self.max_pages]:

            try:
                page = self.reader.read(result["url"])

                research_sources.append({
                    "title": page["title"],
                    "url": page["url"],
                    "content": page["content"],
                })

            except (RuntimeError, ValueError) as error:

                research_sources.append({
                    "title": result["title"],
                    "url": result["url"],
                    "content": "",
                    "error": str(error),
                })

        return {
            "query": query,
            "total_search_results": len(search_results),
            "sources": research_sources,
        }
