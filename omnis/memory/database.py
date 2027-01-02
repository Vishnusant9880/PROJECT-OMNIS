
import sqlite3
import uuid
from pathlib import Path


class MemoryDatabase:

    def __init__(self):
        self.database_path = (
            Path(__file__).resolve().parents[1]
            / "data"
            / "omnis_memory.db"
        )

        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.connection = sqlite3.connect(
            self.database_path
        )

        self.connection.execute("PRAGMA foreign_keys = ON")

        self.create_tables()

    def create_tables(self):

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        existing_table = self.connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name='messages'"
        ).fetchone()

        if existing_table is None:

            self.connection.execute("""
                CREATE TABLE messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (conversation_id)
                        REFERENCES conversations(id)
                        ON DELETE CASCADE
                )
            """)

        else:

            columns = self.connection.execute(
                "PRAGMA table_info(messages)"
            ).fetchall()

            column_names = [column[1] for column in columns]

            # Migrate messages from the previous database format.
            if "conversation_id" not in column_names:

                legacy_id = str(uuid.uuid4())

                self.connection.execute(
                    "INSERT INTO conversations (id, title) VALUES (?, ?)",
                    (legacy_id, "Previous Conversation")
                )

                self.connection.execute(
                    "ALTER TABLE messages ADD COLUMN conversation_id TEXT"
                )

                self.connection.execute(
                    "UPDATE messages SET conversation_id = ? "
                    "WHERE conversation_id IS NULL",
                    (legacy_id,)
                )

        self.connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages(conversation_id, id)
        """)

        self.connection.commit()

    def create_conversation(self, title="New Conversation"):

        conversation_id = str(uuid.uuid4())

        self.connection.execute(
            "INSERT INTO conversations (id, title) VALUES (?, ?)",
            (conversation_id, title)
        )

        self.connection.commit()

        return conversation_id

    def list_conversations(self):

        cursor = self.connection.execute("""
            SELECT id, title, created_at
            FROM conversations
            ORDER BY created_at DESC
        """)

        return cursor.fetchall()

    def save_message(self, conversation_id, role, content):

        self.connection.execute(
            """
            INSERT INTO messages (conversation_id, role, content)
            VALUES (?, ?, ?)
            """,
            (conversation_id, role, content)
        )

        self.connection.commit()

    def load_messages(self, conversation_id):

        cursor = self.connection.execute(
            """
            SELECT role, content
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id
            """,
            (conversation_id,)
        )

        return [
            {"role": role, "content": content}
            for role, content in cursor.fetchall()
        ]

    def clear_messages(self, conversation_id):

        self.connection.execute(
            "DELETE FROM messages WHERE conversation_id = ?",
            (conversation_id,)
        )

        self.connection.commit()

    def close(self):
        self.connection.close()
