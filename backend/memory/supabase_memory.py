try:
    from backend.memory.memory_manager import MemoryManager
except ModuleNotFoundError as exc:
    if exc.name != "backend":
        raise
    from memory.memory_manager import MemoryManager


class SupabaseMemoryManager(MemoryManager):
    """Reuse memory parsing and prompt formatting, with per-user database persistence."""
    def __init__(self, session):
        self.session = session
        rows = session.rows("memory_facts", {"select": "key,value", "order": "key.asc"})
        self.memory = {"facts": {row["key"]: row["value"] for row in rows}}

    def remember(self, key, value):
        from datetime import datetime, timezone
        self.session.table(
            "POST", "memory_facts", params={"on_conflict": "user_id,key"},
            data={"user_id": self.session.user_id, "key": key, "value": value,
                  "updated_at": datetime.now(timezone.utc).isoformat()},
            prefer="resolution=merge-duplicates,return=representation",
        )
        self.memory["facts"][key] = value

    def forget(self, key):
        rows = self.session.table("DELETE", "memory_facts", params={"key": f"eq.{key}"})
        self.memory["facts"].pop(key, None)
        return rows[0]["value"] if rows else None

    def forget_all(self):
        rows = self.session.table("DELETE", "memory_facts")
        self.memory["facts"] = {}
        return len(rows)

    def save(self):
        raise RuntimeError("Use remember/forget to update individual database facts.")
