import httpx


class OllamaClient:
    def __init__(self, base_url, model):
        self.base_url = base_url.rstrip("/")
        self.model = model

    def chat(self, message, system_prompt, history=None):
        messages = [
            {
                "role": "system",
                "content": system_prompt,
            },
        ]
        messages.extend(
            {
                "role": item["role"],
                "content": item["content"],
            }
            for item in (history or [])
            if item.get("role") in {"user", "assistant"} and item.get("content")
        )
        messages.append(
            {
                "role": "user",
                "content": message,
            }
        )

        response = httpx.post(
            f"{self.base_url}/api/chat",
            json={
                "model": self.model,
                "messages": messages,
                "stream": False,
            },
            timeout=120,
        )
        response.raise_for_status()

        data = response.json()
        return data["message"]["content"]
