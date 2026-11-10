# Supabase database setup

The app uses Supabase Auth for accounts and Supabase PostgreSQL for projects,
conversations, messages, and personal memory. Ollama still runs locally.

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

Add these settings to the existing `backend/.env`, keeping the Ollama settings:

```dotenv
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_PUBLISHABLE_KEY=your-publishable-key
```

Add the same URL and key to `frontend/.env` with Vite's prefix:

```dotenv
VITE_API_URL=http://127.0.0.1:8000
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=your-publishable-key
```

Both files are ignored by Git. The `.env.example` files contain placeholders.
Use Node.js 22 or newer for the Supabase JavaScript client.

## 5. Run and sign in

From the project root, install the frontend dependencies:

```bash
npm install --prefix frontend
```

Start Ollama as before. Start the backend in one terminal:

```bash
source .venv/bin/activate
python -m uvicorn backend.main:app --reload
```

Start the frontend in another:

```bash
npm run dev --prefix frontend
```

Restart both servers after changing environment variables. Open
`http://localhost:5173`, choose **Create an account**, and confirm the email.
Then sign in. Existing accounts can use **Sign in** immediately.

The frontend restores sessions and refreshes tokens through the Supabase client.
It attaches the access token to backend requests. FastAPI verifies the token
against Supabase Auth before accessing the Data API with the same token and
publishable key. Routine requests never use a service-role key. All data routes,
including `/health`, require authentication; `/` remains a public liveness check.
Missing Supabase configuration or database errors do not fall back to local data.

Each request constructs its own user memory and tools, including the saved
timezone. New accounts have empty memory; seeded local facts are not shared.
Conversation titles, recent history, project context, counts, and activity
timestamps continue to work. Sign out is available in the top account bar.

## 6. Verify persistence and account isolation

1. Create a project and send a chat message. Check the corresponding tables in
   Supabase Table Editor.
2. Tell J.A.R.V.I.S `Remember that I like tea`. Check `memory_facts`, then reload
   and ask `What do you remember about me?`.
3. Sign out and sign back in; the project and chat should still be present.
4. Use a second account in a private browser window. Its workspace and memory
   should be empty. A request using its token to another account's conversation
   ID must return 404.

Automated checks:

```bash
.venv/bin/python -m unittest discover -s tests
npm run build --prefix frontend
```

The API tests use a simulated Supabase transport, without sending email or
modifying hosted data. Perform the signed-in checks above against your project.

## Existing local data

The legacy SQLite store and JSON memory manager remain for local data and parsing
compatibility, but live API requests use Supabase. Existing `backend/data/jarvis.db`
and `backend/memory/memory.json` are not automatically uploaded or assigned to an
account. Keep them if you want to import that history later. A new Supabase
account starts with an empty workspace.

Ollama remains local. This migration changes storage, not where inference runs.

References:
- https://supabase.com/docs/guides/getting-started/quickstarts/reactjs
- https://supabase.com/docs/guides/database/postgres/row-level-security
- https://supabase.com/docs/guides/getting-started/api-keys
