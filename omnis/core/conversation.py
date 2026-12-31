
from omnis.intelligence.provider import OllamaProvider
from omnis.memory.database import MemoryDatabase


class ConversationManager:
    """Manages multiple persistent conversations."""

    def __init__(
        self,
        provider: OllamaProvider,
        conversation_id: str | None = None,
    ):
        self.provider = provider
        self.memory = MemoryDatabase()

        if conversation_id is None:
            self.conversation_id = (
                self.memory.create_conversation()
            )
        else:
            self.conversation_id = conversation_id

        self.messages = self.memory.load_messages(
            self.conversation_id
        )

    def send(self, user_message: str) -> str:
        """Send a message within the active conversation."""

        user_message = user_message.strip()

        if not user_message:
            return ""

        self.messages.append({
            "role": "user",
            "content": user_message,
        })

        try:
            answer = self.provider.chat(self.messages)

        except Exception:
            self.messages.pop()
            raise

        self.memory.save_message(
            self.conversation_id,
            "user",
            user_message,
        )

        self.messages.append({
            "role": "assistant",
            "content": answer,
        })

        self.memory.save_message(
            self.conversation_id,
            "assistant",
            answer,
        )

        return answer

    def new_conversation(self, title="New Conversation"):
        """Create and switch to a new conversation."""

        self.conversation_id = (
            self.memory.create_conversation(title)
        )

        self.messages = []

        return self.conversation_id

    def switch_conversation(self, conversation_id: str):
        """Switch to an existing conversation."""

        conversations = self.memory.list_conversations()

        valid_ids = [item[0] for item in conversations]

        if conversation_id not in valid_ids:
            raise ValueError("Conversation not found.")

        self.conversation_id = conversation_id

        self.messages = self.memory.load_messages(
            conversation_id
        )

    def list_conversations(self):
        """Return all stored conversations."""

        return self.memory.list_conversations()

    def reset(self):
        """Clear messages in the active conversation."""

        self.memory.clear_messages(self.conversation_id)
        self.messages = []

    def close(self):
        """Close the database connection."""

        self.memory.close()
