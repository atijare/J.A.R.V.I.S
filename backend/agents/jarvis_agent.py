import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

class JarvisAgent:
    def __init__(self, name):
        self.name = name
        api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:
            raise ValueError("OPENAI_API_KEY is missing. Check your .env file.")

        self.client = OpenAI(api_key=api_key)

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