
import requests


class OllamaProvider:
    """Connects OMNIS to a locally running Ollama model."""

    def __init__(
        self,
        model: str = "qwen3.5:4b",
        base_url: str = "http://localhost:11434",
    ):
        self.model = model
        self.api_url = f"{base_url.rstrip('/')}/api/chat"

    def generate(self, message: str) -> str:
        """Send a message to Ollama and return its response."""

        payload = {
            "model": self.model,
            "messages": [
                {"role": "user", "content": message}
            ],
            "stream": False,
            "think": False,
        }

        try:
            response = requests.post(
                self.api_url,
                json=payload,
                timeout=180,
            )
            response.raise_for_status()

            result = response.json()
            return result["message"]["content"].strip()

        except requests.RequestException as error:
            raise RuntimeError(
                f"Could not communicate with Ollama: {error}"
            ) from error
