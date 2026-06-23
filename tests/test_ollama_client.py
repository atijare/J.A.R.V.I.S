import unittest
from unittest.mock import patch

from backend.models.ollama_client import OllamaClient


class OllamaClientTests(unittest.TestCase):
    @patch("backend.models.ollama_client.httpx.post")
    def test_chat_sends_history_before_current_message(self, post):
        post.return_value.json.return_value = {
            "message": {"content": "I remember."},
        }
        client = OllamaClient("http://ollama.test", "test-model")

        response = client.chat(
            message="What did I say?",
            system_prompt="Be helpful.",
            history=[
                {"role": "user", "content": "My code word is cobalt."},
                {"role": "assistant", "content": "Understood."},
            ],
        )

        payload = post.call_args.kwargs["json"]
        self.assertEqual(response, "I remember.")
        self.assertEqual(
            [message["role"] for message in payload["messages"]],
            ["system", "user", "assistant", "user"],
        )
        self.assertEqual(payload["messages"][-1]["content"], "What did I say?")


if __name__ == "__main__":
    unittest.main()
