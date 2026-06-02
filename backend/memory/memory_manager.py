import json
import re
from pathlib import Path


class MemoryManager:
    def __init__(self, memory_path=None):
        self.memory_path = Path(memory_path) if memory_path else Path(__file__).with_name("memory.json")
        self.memory = self._load_memory()

    def _load_memory(self):
        if not self.memory_path.exists():
            return {"facts": {}}

        with self.memory_path.open("r", encoding="utf-8") as memory_file:
            return json.load(memory_file)

    def save(self):
        self.memory_path.parent.mkdir(parents=True, exist_ok=True)

        with self.memory_path.open("w", encoding="utf-8") as memory_file:
            json.dump(self.memory, memory_file, indent=2)

    def remember(self, key, value):
        self.memory.setdefault("facts", {})[key] = value
        self.save()

    def list_facts(self):
        return dict(self.memory.get("facts", {}))

    def forget(self, key):
        facts = self.memory.setdefault("facts", {})

        if key not in facts:
            return None

        value = facts.pop(key)
        self.save()

        return value

    def forget_all(self):
        forgotten_count = len(self.memory.get("facts", {}))
        self.memory["facts"] = {}
        self.save()

        return forgotten_count

    def find_key(self, label):
        facts = self.memory.get("facts", {})
        normalized_label = self._slugify(label)
        aliases = {
            "name": "user_name",
            "my_name": "user_name",
            "what_you_call_me": "address_user_as",
            "call_me": "address_user_as",
            "preferred_address": "address_user_as",
            "address": "address_user_as",
            "where_i_live": "home_location",
            "location": "home_location",
            "home": "home_location",
            "home_location": "home_location",
            "time_zone": "timezone",
            "timezone": "timezone",
        }
        candidate_keys = [
            normalized_label,
            aliases.get(normalized_label),
            f"favorite_{normalized_label}",
        ]

        if normalized_label.startswith("my_"):
            candidate_keys.append(normalized_label.removeprefix("my_"))

        for key in candidate_keys:
            if key in facts:
                return key

        for key in facts:
            if normalized_label == self._slugify(key):
                return key

        return None

    def extract_memory_request(self, message):
        normalized_message = self._normalize_message(message)
        memory_patterns = (
            (r"^call me (?P<value>.+)$", "address_user_as", "preferred address"),
            (r"^my name is (?P<value>.+)$", "user_name", "name"),
            (r"^i live in (?P<value>.+)$", "home_location", "home location"),
            (r"^my timezone is (?P<value>.+)$", "timezone", "timezone"),
            (r"^remember my timezone is (?P<value>.+)$", "timezone", "timezone"),
            (r"^remember my name is (?P<value>.+)$", "user_name", "name"),
            (r"^remember that my name is (?P<value>.+)$", "user_name", "name"),
            (r"^remember that i live in (?P<value>.+)$", "home_location", "home location"),
            (r"^remember that i like (?P<value>.+)$", "likes", "thing you like"),
            (r"^remember that i prefer (?P<value>.+)$", "preference", "preference"),
            (r"^remember that my favorite (?P<key>.+?) is (?P<value>.+)$", None, None),
            (r"^my favorite (?P<key>.+?) is (?P<value>.+)$", None, None),
            (r"^remember my (?P<key>.+?) is (?P<value>.+)$", None, None),
            (r"^remember that (?P<key>.+?) is (?P<value>.+)$", None, None),
        )

        for pattern, key, label in memory_patterns:
            match = re.match(pattern, normalized_message, re.IGNORECASE)

            if not match:
                continue

            if key is None:
                raw_key = match.group("key")

                if "favorite" in pattern:
                    key = f"favorite_{self._slugify(raw_key)}"
                    label = f"favorite {raw_key}"
                else:
                    key = self._slugify(raw_key)
                    label = raw_key

            value = self._clean_value(match.group("value"))

            if not key or not value:
                return None

            return {
                "key": key,
                "label": label,
                "value": value,
            }

        return None

    def recall(self, key, default=None):
        return self.memory.get("facts", {}).get(key, default)

    def build_context(self):
        facts = self.memory.get("facts", {})

        if not facts:
            return ""

        memory_lines = [
            "Known user memory:",
        ]

        for key, value in facts.items():
            memory_lines.append(f"- {key}: {value}")

        return "\n".join(memory_lines)

    def _normalize_message(self, message):
        return " ".join(message.strip().rstrip(".!?").split())

    def _clean_value(self, value):
        return value.strip().strip("\"'")

    def _slugify(self, text):
        normalized_text = re.sub(r"[^a-z0-9]+", "_", text.strip().lower())
        return normalized_text.strip("_")
