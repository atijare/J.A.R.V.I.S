from datetime import datetime, timezone


class SupabaseConversationStore:
    def __init__(self, session):
        self.session = session

    def _insert(self, table, data):
        return self.session.table("POST", table, data={**data, "user_id": self.session.user_id})[0]

    def _one(self, table, id):
        rows = self.session.table("GET", table, params={"id": f"eq.{id}", "select": "*", "limit": 1})
        return rows[0] if rows else None

    def _delete(self, table, id):
        return bool(self.session.table("DELETE", table, params={"id": f"eq.{id}"}))

    def create_project(self, name):
        return self._insert("projects", {"name": name.strip()})

    def get_project(self, project_id):
        return self._one("projects", project_id)

    def list_projects(self):
        rows = self.session.rows("projects", {"select": "*,conversations(count)", "order": "updated_at.desc,id.asc"})
        return [self._with_count(row, "conversations", "conversation_count") for row in rows]

    def delete_project(self, project_id):
        return self._delete("projects", project_id)

    def create_conversation(self, project_id=None):
        if project_id and not self.get_project(project_id):
            raise KeyError("Unknown project")
        return self._insert("conversations", {"project_id": project_id})

    def get_conversation(self, conversation_id):
        return self._one("conversations", conversation_id)

    def list_conversations(self, limit=50, project_id=None):
        params = {"select": "*,messages(count)", "order": "updated_at.desc,id.asc"}
        if project_id is not None:
            params["project_id"] = f"eq.{project_id}"
        if limit is None:
            rows = self.session.rows("conversations", params)
        else:
            rows = self.session.table("GET", "conversations", params={**params, "limit": limit})
        return [self._with_count(row, "messages", "message_count") for row in rows]

    def get_messages(self, conversation_id, limit=None):
        params = {"select": "role,content,created_at", "conversation_id": f"eq.{conversation_id}"}
        if limit is None:
            return self.session.rows("messages", {**params, "order": "id.asc"})
        rows = self.session.table("GET", "messages", params={**params, "order": "id.desc", "limit": limit})
        return list(reversed(rows))

    def get_project_context(self, project_id, exclude_conversation_id=None, limit=30):
        if not project_id:
            return []
        params = {
            "select": "role,content,created_at,conversations!inner(title,project_id)",
            "conversations.project_id": f"eq.{project_id}",
            "order": "id.desc", "limit": limit,
        }
        if exclude_conversation_id:
            params["conversation_id"] = f"neq.{exclude_conversation_id}"
        rows = self.session.table("GET", "messages", params=params)
        return [
            {"role": row["role"], "content": row["content"], "created_at": row["created_at"],
             "conversation_title": row["conversations"]["title"]}
            for row in reversed(rows)
        ]

    def add_message(self, conversation_id, role, content):
        conversation = self.get_conversation(conversation_id)
        if not conversation:
            raise KeyError("Unknown conversation")
        self._insert("messages", {"conversation_id": conversation_id, "role": role, "content": content})
        timestamp = datetime.now(timezone.utc).isoformat()
        self.session.table("PATCH", "conversations", params={"id": f"eq.{conversation_id}"}, data={"updated_at": timestamp})
        if role == "user" and conversation["title"] == "New conversation":
            normalized = " ".join(content.split())
            title = normalized if len(normalized) <= 52 else f"{normalized[:49].rstrip()}..."
            self.session.table("PATCH", "conversations", params={"id": f"eq.{conversation_id}", "title": "eq.New conversation"}, data={"title": title})
        if conversation["project_id"]:
            self.session.table("PATCH", "projects", params={"id": f"eq.{conversation['project_id']}"}, data={"updated_at": timestamp})

    def delete_conversation(self, conversation_id):
        return self._delete("conversations", conversation_id)

    @staticmethod
    def _with_count(row, relation, name):
        row = dict(row)
        row[name] = row.pop(relation)[0]["count"]
        return row
