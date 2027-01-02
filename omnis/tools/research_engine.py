from datetime import date, datetime, timedelta, timezone

from omnis.tools.web_search import WebSearchEngine
from omnis.tools.web_reader import WebPageReader


class ResearchEngine:
    """Coordinates web searching, webpage reading and date validation."""

    PLACEHOLDER_CONTENT = {
        "loading",
        "please wait",
        "just a moment",
        "enable javascript",
        "javascript is required",
        "access denied",
        "page not found",
        "403 forbidden",
        "404 not found",
    }

    def __init__(
        self,
        max_results: int = 7,
        max_pages: int = 5,
    ):
        self.search_engine = WebSearchEngine(
            max_results=max_results
        )

        self.reader = WebPageReader()
        self.max_pages = max_pages

    @staticmethod
    def _normalise_publication_date(value):
        """
        Validate a publication date.

        Rejects invalid values, the Unix epoch placeholder and
        publication dates implausibly far in the future.
        Returns the original date string when valid, otherwise None.
        """

        if not isinstance(value, str):
            return None

        value = value.strip()

        if not value:
            return None

        try:
            parsed = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )

        except ValueError:
            try:
                parsed_date = date.fromisoformat(value)
                parsed = datetime(
                    parsed_date.year,
                    parsed_date.month,
                    parsed_date.day,
                    tzinfo=timezone.utc,
                )

            except ValueError:
                return None

        # Reject the common Unix epoch placeholder.
        if parsed.date() == date(1970, 1, 1):
            return None

        # Reject dates more than one day in the future.
        current_date = datetime.now(timezone.utc).date()

        if parsed.date() > current_date + timedelta(days=1):
            return None

        return value

    @classmethod
    def _is_usable_content(cls, content):
        """Reject empty pages and common browser/error placeholders."""

        if not isinstance(content, str):
            return False

        cleaned = " ".join(content.split())

        if len(cleaned) < 500:
            return False

        if len(cleaned.split()) < 60:
            return False

        if cleaned.lower().strip(" .!:-") in cls.PLACEHOLDER_CONTENT:
            return False

        return True

    def research(self, query: str) -> dict:
        """Search the web and retrieve validated source information."""

        if not isinstance(query, str):
            raise ValueError("Research query must be a string.")

        query = query.strip()

        if not query:
            raise ValueError("Research query cannot be empty.")

        as_of_date = datetime.now().astimezone().date().isoformat()

        search_results = self.search_engine.search(query)

        research_sources = []

        for result in search_results[:self.max_pages]:

            search_title = result.get("title", "")
            search_url = result.get("url", "")
            search_snippet = result.get("snippet", "")

            raw_search_date = result.get("published_date")
            search_date = self._normalise_publication_date(
                raw_search_date
            )

            source = {
                "title": search_title,
                "url": search_url,
                "snippet": search_snippet,
                "published_date": search_date,
                "publication_date_source": (
                    "search_provider" if search_date else "unknown"
                ),
                "publication_date_status": (
                    "available" if search_date else "unknown"
                ),
                "invalid_publication_date": (
                    raw_search_date if raw_search_date and not search_date
                    else None
                ),
                "content": "",
                "content_length": 0,
                "truncated": False,
                "read_successfully": False,
            }

            try:
                if not search_url:
                    raise ValueError(
                        "Search result did not contain a URL."
                    )

                page = self.reader.read(search_url)

                page_content = page.get("content", "")

                if not self._is_usable_content(page_content):
                    raise RuntimeError(
                        "Webpage contained no usable extracted text."
                    )

                raw_page_date = page.get("published_date")
                page_date = self._normalise_publication_date(
                    raw_page_date
                )

                # Prefer a valid date extracted from the actual webpage.
                # Retain a valid search-provider date if page metadata
                # contains an invalid value.
                if page_date:
                    source["published_date"] = page_date
                    source["publication_date_source"] = (
                        page.get(
                            "publication_date_source",
                            "html_metadata",
                        )
                    )
                    source["publication_date_status"] = "available"
                    source["invalid_publication_date"] = None

                elif raw_page_date:
                    source["invalid_publication_date"] = raw_page_date

                source.update({
                    "title": page.get("title") or search_title,
                    "url": page.get("url") or search_url,
                    "content": page_content,
                    "content_length": page.get(
                        "content_length",
                        len(page_content),
                    ),
                    "truncated": page.get("truncated", False),
                    "read_successfully": True,
                })

            except (RuntimeError, ValueError) as error:
                source["read_successfully"] = False
                source["error"] = str(error)

            research_sources.append(source)

        successfully_read = sum(
            1
            for source in research_sources
            if source["read_successfully"]
        )

        failed_to_read = (
            len(research_sources) - successfully_read
        )

        known_dates = sum(
            1
            for source in research_sources
            if source["publication_date_status"] == "available"
        )

        invalid_dates = sum(
            1
            for source in research_sources
            if source["invalid_publication_date"] is not None
        )

        return {
            "query": query,
            "as_of_date": as_of_date,
            "total_search_results": len(search_results),
            "pages_attempted": len(research_sources),
            "successfully_read": successfully_read,
            "failed_to_read": failed_to_read,
            "publication_dates_available": known_dates,
            "publication_dates_unknown": (
                len(research_sources) - known_dates
            ),
            "invalid_publication_dates_rejected": invalid_dates,
            "sources": research_sources,
        }