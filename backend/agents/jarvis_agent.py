from openai import OpenAI

try:
    from backend.config import OPENAI_API_KEY, has_valid_openai_api_key
except ModuleNotFoundError as exc:
    if exc.name != "backend":
        raise
    from config import OPENAI_API_KEY, has_valid_openai_api_key


class JarvisAgent:
    def __init__(self, name):
        self.name = name
        self.client = None

        if has_valid_openai_api_key():
            self.client = OpenAI(api_key=OPENAI_API_KEY)

    def greet(self):
        return f"{self.name} backend MVP online."

    def chat(self, message):
        if self.client is None:
            return (
                "Jarvis error: OPENAI_API_KEY is missing or still set to a "
                "placeholder. Update backend/.env with a valid OpenAI API key."
            )

        try:
            response = self.client.chat.completions.create(
                model="gpt-4.1-mini",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are J.A.R.V.I.S, a smart personal AI assistant. "
                            "Be helpful, concise, proactive, and practical."
                        )
                    },
                    {
                        "role": "user",
                        "content": message
                    }
                ]
            )

            return response.choices[0].message.content

        except Exception:
            return (
                "Jarvis error: I could not reach the AI model. "
                "Check that OPENAI_API_KEY in backend/.env is valid and active."
            )
