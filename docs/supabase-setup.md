# Supabase database setup

This prepares a new hosted database. The running app still uses SQLite and JSON
until authentication and the storage adapters are implemented.

## 1. Create a project

1. Sign in at https://supabase.com/dashboard and create a project.
2. Name it `jarvis-development`, choose your organization and an appropriate
   region, and save the database password in a password manager.
3. Wait for the project to finish provisioning.

## 2. Apply the schema

Open **SQL Editor**, create a query, paste the complete contents of
`supabase/migrations/202611100001_initial_schema.sql`, and run it once.
Use a fresh project: this migration intentionally fails if these tables already
exist rather than overwriting existing data.

The schema contains:

| Table | Purpose |
| --- | --- |
| `projects` | User-owned groups of conversations |
| `conversations` | User-owned chat threads, optionally within a project |
| `messages` | Ordered user and assistant messages |
| `memory_facts` | Personal facts, with one value per key per user |

Supabase Auth manages accounts in `auth.users`. Every application table has a
`user_id` and row-level security (RLS). Composite foreign keys prevent assigning
a conversation or message to another user's parent record. Deleting a project
deletes its conversations and messages, matching the existing app behavior.

## 3. Check the result

In Table Editor, select the `public` schema and check all four tables exist.
Then run this in SQL Editor:

```sql
select tablename, rowsecurity
from pg_tables
where schemaname = 'public'
  and tablename in ('projects', 'conversations', 'messages', 'memory_facts')
order by tablename;

select tablename, policyname, roles, cmd, qual, with_check
from pg_policies
where schemaname = 'public'
  and tablename in ('projects', 'conversations', 'messages', 'memory_facts')
order by tablename;
```

Expect four tables with `rowsecurity = true` and one owner policy per table,
targeting `authenticated`. The SQL Editor normally uses a privileged role, so
seeing rows there does not test isolation between signed-in users. Once the app
is integrated, test with two accounts: each must only read/change its own data,
and cross-user parent references must fail.

## 4. Prepare authentication and connection details

Use email/password authentication initially. In Authentication settings, configure
the local Site URL as `http://localhost:5173` and allow that URL as an auth redirect
for development. Use the same hostname when opening the frontend. Keep email
confirmation enabled and verify the test account's email when signing up.

Find the project URL and publishable key in the Connect dialog or project API
settings. These are the values needed for the upcoming integration. Do not paste
the database password, secret key, or legacy service-role key into chat or put
them in frontend code. Secret/service-role keys bypass RLS.

Do not add credentials yet: the app currently does not read Supabase configuration.
The integration will provide environment examples and ignore local env files.

## 5. Application integration (next phase)

- Add frontend sign-up/sign-in and send the user's access token to FastAPI.
- Verify that token on the backend and replace the global shared memory with
  memory scoped to the authenticated user on each request.
- Access the Supabase Data API using a publishable key plus that user's token,
  so owner policies apply. Do not use an admin key for routine chat requests.
- Replace SQLite conversation storage and JSON memory storage with Supabase
  adapters. Preserve message ordering, titles, project activity timestamps,
  history limits, and project context behavior. The initial schema defaults
  timestamps on creation; the adapters must update activity timestamps on writes.
- Import existing local history and facts under an explicitly selected account,
  preserving UUIDs and timestamps. Keep local originals until verified.
- Test unauthenticated access, isolation between accounts, and all existing chat,
  project, and memory operations before switching storage.

Ollama remains local. This migration changes storage, not where inference runs.

References:
- https://supabase.com/docs/guides/getting-started/quickstarts/reactjs
- https://supabase.com/docs/guides/database/postgres/row-level-security
- https://supabase.com/docs/guides/getting-started/api-keys
