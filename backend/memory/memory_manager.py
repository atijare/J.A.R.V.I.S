import json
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
