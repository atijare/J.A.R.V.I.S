import httpx

try:
    from backend.config import OLLAMA_BASE_URL, OLLAMA_MODEL
    from backend.memory.memory_manager import MemoryManager
    from backend.models.ollama_client import OllamaClient
except ModuleNotFoundError as exc:
    if exc.name != "backend":
        raise
    from config import OLLAMA_BASE_URL, OLLAMA_MODEL
    from memory.memory_manager import MemoryManager
    from models.ollama_client import OllamaClient


SYSTEM_PROMPT = (
    "You are J.A.R.V.I.S, a smart personal AI assistant. "
    "Be helpful, concise, proactive, and practical. "
    "Use the provided memory to personalize responses. "
    "When the memory says how to address the user, follow it."
)


class JarvisAgent:
    def __init__(self, name):
        self.name = name
        self.memory = MemoryManager()
        self.llm = OllamaClient(
            base_url=OLLAMA_BASE_URL,
            model=OLLAMA_MODEL,
        )

    def greet(self):
        return f"{self.name} backend MVP online."

    def chat(self, message):
        try:
            memory_context = self.memory.build_context()
            system_prompt = SYSTEM_PROMPT

            if memory_context:
                system_prompt = f"{SYSTEM_PROMPT}\n\n{memory_context}"

            return self.llm.chat(
                message=message,
                system_prompt=system_prompt,
            )
        except httpx.ConnectError:
            return (
                "Jarvis error: I could not connect to Ollama. "
                "Install Ollama, start it, and pull the configured Qwen model."
            )
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                return (
                    f"Jarvis error: Ollama model '{OLLAMA_MODEL}' was not found. "
                    f"Run: ollama pull {OLLAMA_MODEL}"
                )

            return (
                "Jarvis error: Ollama returned an error while generating a response."
            )
        except httpx.TimeoutException:
            return (
                "Jarvis error: Ollama took too long to respond. "
                "Try a smaller model or give it another moment."
            )
