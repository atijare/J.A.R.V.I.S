import tempfile
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
