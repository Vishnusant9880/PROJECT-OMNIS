
class Orchestrator:
    """Determines which capability should handle a request."""

    def __init__(self):
        self.research_keywords = [
            "latest",
            "today",
            "current",
            "currently",
            "recent",
            "news",
            "updates",
            "who won",
            "winner",
            "results",
            "stock price",
            "share price",
            "market price",
            "weather",
            "forecast",
            "this week",
            "this month",
            "2027",
            "2026",
        ]

    def route(self, user_message: str) -> str:
        """Return the required capability for a user request."""

        message = user_message.lower().strip()

        if not message:
            return "local"

        for keyword in self.research_keywords:

            if keyword in message:
                return "research"

        return "local"
