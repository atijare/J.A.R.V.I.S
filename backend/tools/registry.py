from dataclasses import dataclass

try:
    from backend.memory.memory_manager import MemoryManager
    from backend.tools.date_time import DateTimeTool
    from backend.tools.weather import WeatherTool
except ModuleNotFoundError as exc:
    if exc.name != "backend":
        raise
    from memory.memory_manager import MemoryManager
    from tools.date_time import DateTimeTool
    from tools.weather import WeatherTool


@dataclass
class ToolResult:
    name: str
    direct_response: str | None = None
    prompt_context: str | None = None
    prompt_instruction: str | None = None

    @property
    def should_answer_directly(self):
        return self.direct_response is not None


class ToolRegistry:
    def __init__(self, memory=None, date_time_tool=None, weather_tool=None):
        self.memory = memory or MemoryManager()
        self.date_time_tool = date_time_tool or DateTimeTool()
        self.weather_tool = weather_tool or WeatherTool()

    def get_background_context(self):
        return self.date_time_tool.get_current_datetime().to_prompt_context()

    def resolve(self, message):
        memory_result = self._resolve_memory(message)

        if memory_result:
            return memory_result

        if self._is_datetime_request(message):
            return ToolResult(
                name="date_time",
                direct_response=self.date_time_tool.get_current_datetime().to_user_response(),
            )

        if self._is_weather_request(message):
            weather_result = self.weather_tool.get_weather(
                location=self._extract_weather_location(message),
            )

            return ToolResult(
                name="weather",
                prompt_context=weather_result.to_prompt_context(),
                prompt_instruction=(
                    "Use this live weather data to answer the user. "
                    "Do not say you lack real-time weather access. "
                    "Answer naturally and briefly."
                ),
            )

        return None

    def _resolve_memory(self, message):
        memory_request = self.memory.extract_memory_request(message)

        if not memory_request:
            return None

        self.memory.remember(memory_request["key"], memory_request["value"])

        if memory_request["key"] == "timezone":
            self.date_time_tool.timezone = memory_request["value"]

        return ToolResult(
            name="memory",
            direct_response=(
                "I'll remember that "
                f"your {memory_request['label']} is {memory_request['value']}."
            ),
        )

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
