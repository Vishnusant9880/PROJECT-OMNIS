
from omnis.tools.web_search import WebSearchEngine


def register_builtin_tools(registry):
    """Register approved built-in tools with OMNIS."""

    search_engine = WebSearchEngine(max_results=5)

    def web_search(query: str):
        """Search the internet."""

        results = search_engine.search(query)

        return {
            "query": query,
            "results": results,
            "result_count": len(results),
        }

    registry.register(
        name="web_search",
        description=(
            "Search the internet for information. "
            "Use this when the user asks about current events, "
            "recent developments, or information requiring "
            "external research."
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

    return registry
