from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from uuid import uuid4

try:
    from backend.config import CONVERSATION_DB_PATH
except ModuleNotFoundError as exc:
    if exc.name != "backend":
        raise
    from config import CONVERSATION_DB_PATH


class ConversationStore:
    def __init__(self, database_path=None):
        self.database_path = Path(database_path or CONVERSATION_DB_PATH)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connect(self):
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")

        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize(self):
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_messages_conversation
                ON messages(conversation_id, id);
                """
            )

    def create_conversation(self):
        conversation_id = str(uuid4())
        timestamp = self._timestamp()

        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO conversations (id, title, created_at, updated_at)
                VALUES (?, ?, ?, ?)
                """,
                (conversation_id, "New conversation", timestamp, timestamp),
            )

        return self.get_conversation(conversation_id)

    def get_conversation(self, conversation_id):
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT id, title, created_at, updated_at
                FROM conversations
                WHERE id = ?
                """,
                (conversation_id,),
            ).fetchone()

        return dict(row) if row else None

    def list_conversations(self, limit=50):
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    conversations.id,
                    conversations.title,
                    conversations.created_at,
                    conversations.updated_at,
                    COUNT(messages.id) AS message_count
                FROM conversations
                LEFT JOIN messages ON messages.conversation_id = conversations.id
                GROUP BY conversations.id
                ORDER BY conversations.updated_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [dict(row) for row in rows]

    def get_messages(self, conversation_id, limit=None):
        query = (
            "SELECT role, content, created_at FROM messages "
            "WHERE conversation_id = ? ORDER BY id ASC"
        )
        parameters = [conversation_id]

        if limit is not None:
            query = (
                "SELECT role, content, created_at FROM ("
                "SELECT id, role, content, created_at FROM messages "
                "WHERE conversation_id = ? ORDER BY id DESC LIMIT ?"
                ") ORDER BY id ASC"
            )
            parameters.append(limit)

        with self._connect() as connection:
            rows = connection.execute(query, parameters).fetchall()

        return [dict(row) for row in rows]

    def add_message(self, conversation_id, role, content):
        timestamp = self._timestamp()

        with self._connect() as connection:
            conversation = connection.execute(
                "SELECT title FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()

            if not conversation:
                raise KeyError(f"Unknown conversation: {conversation_id}")

            connection.execute(
                """
                INSERT INTO messages (conversation_id, role, content, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (conversation_id, role, content, timestamp),
            )

            if role == "user" and conversation["title"] == "New conversation":
                connection.execute(
                    "UPDATE conversations SET title = ? WHERE id = ?",
                    (self._title_from_message(content), conversation_id),
                )

            connection.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (timestamp, conversation_id),
            )

    def delete_conversation(self, conversation_id):
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM conversations WHERE id = ?",
                (conversation_id,),
            )

        return cursor.rowcount > 0

    def _title_from_message(self, message):
        normalized = " ".join(message.split())
        return normalized if len(normalized) <= 52 else f"{normalized[:49].rstrip()}..."

    def _timestamp(self):
        return datetime.now(timezone.utc).isoformat(timespec="seconds")
