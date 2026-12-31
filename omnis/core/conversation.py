
from omnis.intelligence.provider import OllamaProvider
from omnis.memory.database import MemoryDatabase


class ConversationManager:
    """Manages conversations with persistent local memory."""

    def __init__(self, provider: OllamaProvider):
        self.provider = provider
        self.memory = MemoryDatabase()

        # Restore previous conversation history
        self.messages = self.memory.load_messages()

    def send(self, user_message: str) -> str:
        """Send a message and save the conversation."""

        self.messages.append({
            "role": "user",
            "content": user_message,
        })

        try:
            answer = self.provider.chat(self.messages)

        except Exception:
            self.messages.pop()
            raise

        self.memory.save_message("user", user_message)

        self.messages.append({
            "role": "assistant",
            "content": answer,
        })

        self.memory.save_message("assistant", answer)

        return answer

    def reset(self):
        """Clear the current conversation."""

        self.messages.clear()
        self.memory.clear_messages()

    def close(self):
        """Close the database connection."""

        self.memory.close()
