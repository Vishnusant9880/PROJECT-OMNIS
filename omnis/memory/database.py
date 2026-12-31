
import sqlite3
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

        self.create_tables()

    def create_tables(self):

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        self.connection.commit()

    def save_message(self, role, content):

        self.connection.execute(
            "INSERT INTO messages (role, content) VALUES (?, ?)",
            (role, content)
        )

        self.connection.commit()

    def load_messages(self):

        cursor = self.connection.execute(
            "SELECT role, content FROM messages ORDER BY id"
        )

        return [
            {"role": role, "content": content}
            for role, content in cursor.fetchall()
        ]

    def clear_messages(self):

        self.connection.execute("DELETE FROM messages")
        self.connection.commit()

    def close(self):
        self.connection.close()
