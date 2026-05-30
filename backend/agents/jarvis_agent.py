from openai import OpenAI

try:
    from backend.config import OPENAI_API_KEY
except ModuleNotFoundError as exc:
    if exc.name != "backend":
        raise
    from config import OPENAI_API_KEY


class JarvisAgent:
    def __init__(self, name):
        self.name = name

        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is missing. Check your .env file.")

        self.client = OpenAI(api_key=OPENAI_API_KEY)

    def greet(self):
        return f"{self.name} backend MVP online."

    def chat(self, message):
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

        except Exception as e:
            return f"Jarvis error: {str(e)}"
