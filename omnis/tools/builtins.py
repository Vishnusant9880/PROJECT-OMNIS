from omnis.tools.web_search import WebSearchEngine
from omnis.tools.research_engine import ResearchEngine


def register_builtin_tools(registry):
    """Register approved built-in tools with OMNIS."""

    # Tool 1: Quick internet search
    search_engine = WebSearchEngine(max_results=5)

    def web_search(query: str):
        """Search the internet and return search snippets."""

        results = search_engine.search(query)

        return {
            "query": query,
            "results": results,
            "result_count": len(results),
        }

    registry.register(
        name="web_search",
        description=(
            "Perform a quick internet search and retrieve titles, "
            "URLs and snippets. Use this for simple lookups or "
            "when a quick overview is sufficient."
        ),
        parameters={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "A specific internet search query."
                }
            },
            "required": ["query"],
            "additionalProperties": False
        },
        handler=web_search
    )

    # Tool 2: Deeper research with webpage extraction
    research_engine = ResearchEngine(
        max_results=7,
        max_pages=5,
    )

    # Match the WebPageReader extraction limit.
    research_engine.reader.max_characters = 3500

    def web_research(query: str):
        """Search, read and validate sources for deeper research."""

        report = research_engine.research(query)

        compact_sources = []

        for source in report["sources"]:

            content = source.get("content", "")

            if not isinstance(content, str):
                content = ""

            compact_sources.append({
                "title": source.get("title", ""),
                "url": source.get("url", ""),
                "snippet": source.get("snippet", "")[:400],
                "published_date": source.get("published_date"),
                "publication_date_source": source.get(
                    "publication_date_source",
                    "unknown",
                ),
                "publication_date_status": source.get(
                    "publication_date_status",
                    "unknown",
                ),
                "invalid_publication_date": source.get(
                    "invalid_publication_date"
                ),

                # Preserve the full extracted text up to the reader limit.
                "content": content[:3500],

                "content_length": source.get(
                    "content_length",
                    len(content),
                ),
                "truncated": source.get("truncated", False),
                "read_successfully": source.get(
                    "read_successfully",
                    False,
                ),
                "error": source.get("error"),
            })

        return {
            "query": report["query"],
            "as_of_date": report["as_of_date"],
            "total_search_results": report["total_search_results"],
            "pages_attempted": report["pages_attempted"],
            "successfully_read": report["successfully_read"],
            "failed_to_read": report["failed_to_read"],
            "publication_dates_available": (
                report["publication_dates_available"]
            ),
            "publication_dates_unknown": (
                report["publication_dates_unknown"]
            ),
            "invalid_publication_dates_rejected": (
                report["invalid_publication_dates_rejected"]
            ),
            "sources": compact_sources,
        }

    registry.register(
        name="web_research",
        description=(
            "Perform detailed internet research. Retrieve webpage "
            "content, publication dates, URLs and read status. "
            "Use this for detailed research, comparisons and "
            "evidence-based analysis.\n\n"

            "DATE AND TIMELINE RULES:\n"
            "1. Use the as_of_date returned by the research tool "
            "as the reference date for elapsed-time calculations.\n"
            "2. Calculate elapsed time from actual dates. Do not "
            "confuse a year or quarter with an exact start date.\n"
            "3. If a source only gives a quarter, provide an "
            "approximate interval rather than inventing an exact date.\n"
            "4. Distinguish initial production locations, later "
            "operational locations and announced future locations.\n"
            "5. Use only valid publication dates. If a date is unknown "
            "or rejected, report it as unknown.\n"
            "6. Distinguish confirmed production from plans, targets "
            "and company projections.\n"
            "7. Cite only URLs returned by OMNIS tools."
        ),
        parameters={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "A focused research question."
                }
            },
            "required": ["query"],
            "additionalProperties": False
        },
        handler=web_research
    )

    return registry