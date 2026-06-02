import httpx

try:
    from backend.config import OLLAMA_BASE_URL, OLLAMA_MODEL
    from backend.memory.memory_manager import MemoryManager
    from backend.models.ollama_client import OllamaClient
    from backend.tools.date_time import DateTimeTool
    from backend.tools.weather import WeatherTool
except ModuleNotFoundError as exc:
    if exc.name != "backend":
        raise
    from config import OLLAMA_BASE_URL, OLLAMA_MODEL
    from memory.memory_manager import MemoryManager
    from models.ollama_client import OllamaClient
    from tools.date_time import DateTimeTool
    from tools.weather import WeatherTool


SYSTEM_PROMPT = (
    "You are J.A.R.V.I.S, a smart personal AI assistant. "
    "Be helpful, concise, proactive, and practical. "
    "Use the provided memory to personalize responses. "
    "When the memory says how to address the user, follow it exactly. "
    "Use the user's preferred form of address instead of their name unless asked."
)


class JarvisAgent:
    def __init__(self, name):
        self.name = name
        self.memory = MemoryManager()
        self.date_time_tool = DateTimeTool()
        self.weather_tool = WeatherTool()
        self.llm = OllamaClient(
            base_url=OLLAMA_BASE_URL,
            model=OLLAMA_MODEL,
        )

    def greet(self):
        return f"{self.name} backend MVP online."

    def chat(self, message):
        try:
            memory_request = self.memory.extract_memory_request(message)

            if memory_request:
                self.memory.remember(memory_request["key"], memory_request["value"])

                if memory_request["key"] == "timezone":
                    self.date_time_tool.timezone = memory_request["value"]

                return self._format_direct_response(
                    "I’ll remember that "
                    f"your {memory_request['label']} is {memory_request['value']}."
                )

            system_prompt = self._build_system_prompt()

            if self._is_datetime_request(message):
                return self._format_direct_response(
                    self.date_time_tool.get_current_datetime().to_user_response()
                )

            if self._is_weather_request(message):
                weather_result = self.weather_tool.get_weather(
                    location=self._extract_weather_location(message),
                )
                weather_context = weather_result.to_prompt_context()
                weather_prompt = (
                    f"{message}\n\n"
                    f"Use this live weather data to answer the user:\n"
                    f"{weather_context}\n\n"
                    "Do not say you lack real-time weather access. "
                    "Answer naturally and briefly."
                )

                return self.llm.chat(
                    message=weather_prompt,
                    system_prompt=system_prompt,
                )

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

    def _build_system_prompt(self):
        context_parts = [
            SYSTEM_PROMPT,
            self.date_time_tool.get_current_datetime().to_prompt_context(),
        ]
        memory_context = self.memory.build_context()

        if memory_context:
            context_parts.append(memory_context)

        return "\n\n".join(context_parts)

    def _format_direct_response(self, response):
        address_user_as = self.memory.recall("address_user_as")

        if not address_user_as:
            return response

        if response.startswith("It "):
            response = f"it {response[3:]}"

        return f"{address_user_as}, {response}"

    def _is_datetime_request(self, message):
        normalized_message = message.lower()
        datetime_keywords = (
            "what time",
            "current time",
            "time is it",
            "what date",
            "current date",
            "what day",
            "today's date",
            "todays date",
            "day is it",
        )

        return any(keyword in normalized_message for keyword in datetime_keywords)

    def _is_weather_request(self, message):
        normalized_message = message.lower()
        weather_keywords = (
            "weather",
            "temperature",
            "forecast",
            "raining",
            "rain",
            "hot",
            "cold",
        )

        return any(keyword in normalized_message for keyword in weather_keywords)

    def _extract_weather_location(self, message):
        normalized_message = message.lower()

        if "berlin" in normalized_message:
            return "Berlin"

        if "garner" in normalized_message or "north carolina" in normalized_message:
            return "Garner, North Carolina"

        return self.memory.recall("home_location", "Garner, North Carolina")
