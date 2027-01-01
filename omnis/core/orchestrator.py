
from datetime import datetime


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
        ]

        self.system_keywords = [
            "what is the date",
            "what's the date",
            "today's date",
            "what time is it",
            "current time",
            "system time",
        ]

    def route(self, user_message: str) -> str:

        message = user_message.lower().strip()

        if not message:
            return "local"

        # Check system-related requests first.
        for keyword in self.system_keywords:

            if keyword in message:
                return "system"

        # Check requests requiring external information.
        for keyword in self.research_keywords:

            if keyword in message:
                return "research"

        # Default to local intelligence.
        return "local"

    def get_system_information(self) -> str:
        """Retrieve the local system date and time."""

        now = datetime.now()

        return (
            f"Today's date is {now.strftime('%A, %d %B %Y')}. "
            f"The current local time is {now.strftime('%I:%M %p')}."
        )
