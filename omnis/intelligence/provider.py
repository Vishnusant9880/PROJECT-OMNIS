import requests


class OllamaProvider:
    """Connects OMNIS to a locally running Ollama model."""

    def __init__(
        self,
        model: str = "qwen3.5:4b",
        base_url: str = "http://localhost:11434",
        context_length: int = 16384,
    ):
        self.model = model
        self.context_length = context_length
        self.api_url = f"{base_url.rstrip('/')}/api/chat"

    def _send_request(self, messages, tools=None):
        """Send a request to Ollama and return the response message."""

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "think": False,
            "options": {
                "num_ctx": self.context_length,
            },
        }

        if tools is not None:
            payload["tools"] = tools

        try:
            response = requests.post(
                self.api_url,
                json=payload,
                timeout=180,
            )

            response.raise_for_status()

            result = response.json()

            if "message" not in result:
                raise RuntimeError(
                    "Ollama returned an invalid response."
                )

            return result["message"]

        except requests.HTTPError as error:
            response = error.response

            status_code = (
                response.status_code
                if response is not None
                else "Unknown"
            )

            details = (
                response.text
                if response is not None
                else str(error)
            )

            raise RuntimeError(
                f"Ollama API error ({status_code}): {details}"
            ) from error

        except requests.RequestException as error:
            raise RuntimeError(
                f"Could not communicate with Ollama: {error}"
            ) from error

    def chat(self, messages: list[dict]) -> str:
        """Send normal conversation history to Ollama."""

        message = self._send_request(messages)

        return message.get("content", "").strip()

    def chat_with_tools(
        self,
        messages: list[dict],
        tools: list[dict],
    ) -> dict:
        """Send conversation history with available tool definitions."""

        message = self._send_request(
            messages,
            tools=tools,
        )

        return {
            "content": message.get("content", "").strip(),
            "tool_calls": message.get("tool_calls", []),
            "role": message.get("role", "assistant"),
        }

    def generate(self, message: str) -> str:
        """Generate a response to a single message."""

        return self.chat([
            {"role": "user", "content": message}
        ])