"""Request-scoped Supabase access using a verified end-user token, never an admin key."""
from uuid import UUID

import httpx
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

try:
    from backend.config import SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY
except ModuleNotFoundError as exc:
    if exc.name != "backend":
        raise
    from config import SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY


bearer = HTTPBearer(auto_error=False)


class SupabaseSession:
    def __init__(self, token, transport=None):
        if not SUPABASE_URL or not SUPABASE_PUBLISHABLE_KEY:
            raise HTTPException(503, "Supabase is not configured on the backend.")
        if not SUPABASE_PUBLISHABLE_KEY.startswith("sb_publishable_"):
            raise HTTPException(503, "Configure a Supabase publishable key for user-scoped access.")
        self.client = httpx.Client(
            base_url=SUPABASE_URL,
            headers={"apikey": SUPABASE_PUBLISHABLE_KEY, "Authorization": f"Bearer {token}"},
            timeout=20,
            transport=transport,
        )
        self.user_id = None

    def close(self):
        self.client.close()

    def verify(self):
        user = self.request("GET", "/auth/v1/user")
        try:
            self.user_id = str(UUID(user["id"]))
        except (KeyError, ValueError, TypeError):
            raise HTTPException(401, "Invalid session. Please sign in again.") from None

    def request(self, method, path, **kwargs):
        try:
            response = self.client.request(method, path, **kwargs)
        except httpx.RequestError:
            raise HTTPException(503, "Supabase is unreachable. Please try again.") from None
        if response.status_code == 401:
            raise HTTPException(401, "Your session is invalid or expired. Please sign in again.")
        if response.status_code == 403:
            raise HTTPException(403, "You do not have permission to access this data.")
        if response.is_error:
            # Never forward Supabase response bodies, headers, or tokens to the browser.
            raise HTTPException(503, "Supabase could not complete this request. Check the database setup.")
        return response.json() if response.content else None

    def table(self, method, table, *, params=None, data=None, prefer=None):
        query = {"user_id": f"eq.{self.user_id}", **(params or {})}
        # Filters are an extra guard; RLS is enforced using the same user's token.
        query["user_id"] = f"eq.{self.user_id}"
        return self.request(
            method, f"/rest/v1/{table}", params=query, json=data,
            headers={"Prefer": prefer or "return=representation"},
        )

    def rows(self, table, params):
        """Page full history/memory rather than silently stopping at the API row cap."""
        result = []
        offset = 0
        while True:
            page = self.table("GET", table, params={**params, "offset": offset, "limit": 500})
            result.extend(page)
            if len(page) < 500:
                return result
            offset += len(page)


def get_session(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(401, "Please sign in.", headers={"WWW-Authenticate": "Bearer"})
    session = SupabaseSession(credentials.credentials)
    try:
        session.verify()
        yield session
    finally:
        session.close()
