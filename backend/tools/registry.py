from dataclasses import dataclass
import re

try:
    from backend.config import USER_TIMEZONE
    from backend.memory.memory_manager import MemoryManager
    from backend.tools.date_time import DateTimeTool
    from backend.tools.weather import WeatherTool
except ModuleNotFoundError as exc:
    if exc.name != "backend":
        raise
    from config import USER_TIMEZONE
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
        self.date_time_tool = date_time_tool or DateTimeTool(
            timezone=self.memory.recall("timezone", USER_TIMEZONE)
        )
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
        memory_management_result = self._resolve_memory_management(message)

        if memory_management_result:
            return memory_management_result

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

    def _resolve_memory_management(self, message):
        normalized_message = " ".join(message.strip().rstrip(".!?").split())

        if self._is_memory_list_request(normalized_message):
            return ToolResult(
                name="memory",
                direct_response=self._format_memory_list(),
            )

        if self._is_forget_all_request(normalized_message):
            forgotten_count = self.memory.forget_all()

            return ToolResult(
                name="memory",
                direct_response=(
                    "I cleared all stored memory facts."
                    if forgotten_count
                    else "I do not have any stored memory facts to clear."
                ),
            )

        forget_match = re.match(
            r"^(forget|delete|remove) (?P<label>.+)$",
            normalized_message,
            re.IGNORECASE,
        )

        if not forget_match:
            return None

        label = self._clean_forget_label(forget_match.group("label"))
        key = self.memory.find_key(label)

        if not key:
            return ToolResult(
                name="memory",
                direct_response=f"I could not find a stored memory for {label}.",
            )

        forgotten_value = self.memory.forget(key)

        if key == "timezone":
            self.date_time_tool.timezone = self.memory.recall("timezone", USER_TIMEZONE)

        return ToolResult(
            name="memory",
            direct_response=f"I forgot your {self._humanize_key(key)}: {forgotten_value}.",
        )

    def _is_memory_list_request(self, message):
        normalized_message = message.lower()
        list_phrases = (
            "what do you remember",
            "what do you know about me",
            "show memory",
            "show my memory",
            "list memory",
            "list memories",
            "list my memories",
        )

        return any(phrase in normalized_message for phrase in list_phrases)

    def _is_forget_all_request(self, message):
        normalized_message = message.lower()
        forget_all_phrases = (
            "forget everything",
            "forget all",
            "clear memory",
            "clear my memory",
            "delete all memory",
            "delete my memory",
            "remove all memory",
        )

        return any(phrase in normalized_message for phrase in forget_all_phrases)

    def _format_memory_list(self):
        facts = self.memory.list_facts()

        if not facts:
            return "I do not have any stored memory facts yet."

        memory_lines = ["Here is what I remember:"]

        for key, value in facts.items():
            memory_lines.append(f"- {self._humanize_key(key)}: {value}")

        return "\n".join(memory_lines)

    def _clean_forget_label(self, label):
        normalized_label = label.strip()
        prefixes = (
            "my ",
            "that my ",
            "that i ",
            "what you remember about my ",
            "what you know about my ",
        )

        for prefix in prefixes:
            if normalized_label.lower().startswith(prefix):
                return normalized_label[len(prefix):].strip()

        return normalized_label

    def _humanize_key(self, key):
        labels = {
            "address_user_as": "preferred address",
            "home_location": "home location",
            "user_name": "name",
        }

        if key in labels:
            return labels[key]

        return key.replace("_", " ")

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
