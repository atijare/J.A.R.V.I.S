import tempfile
import unittest
from pathlib import Path
import sqlite3

from backend.conversations.conversation_store import ConversationStore


class ConversationStoreTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        database_path = Path(self.temporary_directory.name) / "test.db"
        self.store = ConversationStore(database_path=database_path)

    def tearDown(self):
        self.temporary_directory.cleanup()

    def test_conversation_lifecycle(self):
        conversation = self.store.create_conversation()

        self.store.add_message(conversation["id"], "user", "Help me plan a launch")
        self.store.add_message(conversation["id"], "assistant", "Certainly.")

        conversations = self.store.list_conversations()
        messages = self.store.get_messages(conversation["id"])

        self.assertEqual(conversations[0]["title"], "Help me plan a launch")
        self.assertEqual(conversations[0]["message_count"], 2)
        self.assertEqual([message["role"] for message in messages], ["user", "assistant"])
        self.assertTrue(self.store.delete_conversation(conversation["id"]))
        self.assertIsNone(self.store.get_conversation(conversation["id"]))

    def test_recent_history_is_returned_in_chronological_order(self):
        conversation = self.store.create_conversation()

        for index in range(6):
            role = "user" if index % 2 == 0 else "assistant"
            self.store.add_message(conversation["id"], role, f"message {index}")

        recent_messages = self.store.get_messages(conversation["id"], limit=4)

        self.assertEqual(
            [message["content"] for message in recent_messages],
            ["message 2", "message 3", "message 4", "message 5"],
        )

    def test_project_groups_chats_and_shares_sibling_context(self):
        project = self.store.create_project("Apollo")
        first_chat = self.store.create_conversation(project_id=project["id"])
        second_chat = self.store.create_conversation(project_id=project["id"])

        self.store.add_message(first_chat["id"], "user", "The launch color is amber.")
        self.store.add_message(first_chat["id"], "assistant", "Understood.")
        self.store.add_message(second_chat["id"], "user", "This stays in the current chat.")

        sibling_context = self.store.get_project_context(
            project["id"],
            exclude_conversation_id=second_chat["id"],
        )
        projects = self.store.list_projects()

        self.assertEqual(projects[0]["conversation_count"], 2)
        self.assertEqual(first_chat["project_id"], project["id"])
        self.assertEqual(
            [message["content"] for message in sibling_context],
            ["The launch color is amber.", "Understood."],
        )
        self.assertTrue(self.store.delete_project(project["id"]))
        self.assertIsNone(self.store.get_project(project["id"]))
        self.assertIsNone(self.store.get_conversation(first_chat["id"]))

    def test_existing_database_is_migrated_with_project_id(self):
        migration_path = Path(self.temporary_directory.name) / "legacy.db"

        with sqlite3.connect(migration_path) as connection:
            connection.execute(
                """
                CREATE TABLE conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
        connection.close()

        ConversationStore(database_path=migration_path)

        with sqlite3.connect(migration_path) as connection:
            columns = {
                row[1]
                for row in connection.execute("PRAGMA table_info(conversations)").fetchall()
            }
        connection.close()

        self.assertIn("project_id", columns)


if __name__ == "__main__":
    unittest.main()
