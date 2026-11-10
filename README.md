# J.A.R.V.I.S

J.A.R.V.I.S is an AI assistant with a FastAPI backend and a React/Vite frontend. It talks to a local Ollama model, stores account data in Supabase, and can answer weather questions using live Open-Meteo data.

## Supabase setup and sign-in

Follow [the Supabase setup guide](docs/supabase-setup.md) before starting the app.
It covers the database migration, environment variables, email confirmation,
sign-in, and verification. Supabase is required for live chat and project APIs.
Existing local SQLite history and JSON memory are preserved but are not
automatically imported into accounts.

## Features

- Local chat assistant powered by Ollama
- FastAPI backend with a `/chat` endpoint
- React frontend with a J.A.R.V.I.S-style assistant console
- Persistent conversation history with separate, reopenable chat threads
- Projects that group chats and share relevant context between their threads
- Per-user memory stored in Supabase `memory_facts`
- Weather tool using Open-Meteo current conditions
- Date, time, and timezone awareness for user-local responses
- Configurable model, Ollama URL, weather API URL, and user timezone through `.env`

## Tech Stack

- Python
- FastAPI
- Pydantic
- HTTPX
- python-dotenv
- Uvicorn
- React
- Vite
- Lucide React
- Ollama

## Project Structure

```text
.
+-- backend/
|   +-- agents/
|   |   +-- jarvis_agent.py
|   +-- memory/
|   |   +-- memory_manager.py
|   |   +-- memory.json
|   +-- models/
|   |   +-- ollama_client.py
|   +-- tools/
|   |   +-- date_time.py
|   |   +-- registry.py
|   |   +-- weather.py
|   +-- voice/
|   +-- .env.example
|   +-- config.py
|   +-- main.py
|   +-- requirements.txt
+-- frontend/
|   +-- src/
|   |   +-- main.jsx
|   |   +-- styles.css
|   +-- index.html
|   +-- package.json
+-- docs/
+-- tests/
+-- requirements.txt
+-- README.md
```

## Requirements

Before running the project, install:

- Python 3.11 or newer
- Node.js 22 or newer
- Ollama
- A Supabase project with the schema applied and email/password Auth enabled

## Setup

Clone the repository:

```powershell
git clone <your-repository-url>
cd J.A.R.V.I.S
```

Create and activate a Python virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Install the Python dependencies:

```powershell
pip install -r requirements.txt
```

Install the frontend dependencies:

```powershell
cd frontend
npm install
cd ..
```

Install the local Ollama model:

```powershell
ollama pull qwen2.5:7b
```

## Environment Variables

Create a file named `.env` inside `backend/` if you want to override the default settings:

```text
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen2.5:7b
WEATHER_API_URL=https://api.open-meteo.com/v1/forecast
USER_TIMEZONE=America/New_York
CONVERSATION_DB_PATH=data/jarvis.db
HISTORY_MAX_MESSAGES=20
PROJECT_CONTEXT_MAX_MESSAGES=30
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_PUBLISHABLE_KEY=your-publishable-key
```

Set the Supabase URL and publishable key to your project's actual values. These
are required; the other settings have defaults. Copy `frontend/.env.example` to
`frontend/.env` and set the same URL and key there with the `VITE_` prefix.

You can copy the example file:

```powershell
copy backend\.env.example backend\.env
```

## Run The App

Start Ollama first:

```powershell
ollama serve
```

In a separate terminal, start the backend from the project root:

```powershell
uvicorn backend.main:app --reload
```

The backend runs at:

```text
http://127.0.0.1:8000
```

In another terminal, start the frontend:

```powershell
cd frontend
npm run dev
```

Open the frontend in your browser:

```text
http://localhost:5173
```

For authentication, open **http://localhost:5173**, matching the Supabase Site URL.
Create an account, confirm your email, and sign in to use the workspace.

## API

Health/root endpoint:

```http
GET /
```

System health endpoint (requires a signed-in user's bearer token):

```http
GET /health
```

The health endpoint reports backend status, Ollama reachability, configured model availability, Supabase memory availability, registered tools, timezone, and weather configuration. All data endpoints below also require `Authorization: Bearer <access_token>`.

Chat endpoint:

```http
POST /chat
```

Example request body:

```json
{
  "message": "What is the weather today?",
  "conversation_id": null
}
```

Example response:

```json
{
  "user_message": "What is the weather today?",
  "jarvis_response": "...",
  "conversation_id": "..."
}
```

Omit `conversation_id` (or send `null`) to begin a new thread. Send the returned
ID with later messages so J.A.R.V.I.S can use that thread's recent messages as
context.

Conversation endpoints:

```http
POST   /conversations
GET    /conversations
GET    /conversations/{conversation_id}
DELETE /conversations/{conversation_id}
```

Project endpoints:

```http
POST   /projects
GET    /projects
GET    /projects/{project_id}
DELETE /projects/{project_id}
```

Chats created inside the same project share recent context. This allows a new
project chat to use relevant details established in another project chat while
keeping General chats and other projects isolated.

Conversation threads are stored in Supabase, scoped to the signed-in user. The frontend
can create a new chat, reopen previous chats, and delete chats from the sidebar.

## Memory

J.A.R.V.I.S stores each account's memory in the Supabase table:

```text
public.memory_facts
```

J.A.R.V.I.S can also save new facts when the user clearly asks it to remember something. Examples:

```text
Remember that I like concise answers.
Remember that my favorite programming language is Python.
Call me Boss.
My timezone is America/Chicago.
I live in Garner, North Carolina.
```

It can also list or delete stored memory:

```text
What do you remember about me?
Forget my favorite programming language.
Forget my timezone.
Forget everything about me.
```

New accounts start with empty memory. The legacy local JSON file may include
the following example facts, which are not automatically loaded into accounts:

```json
{
  "facts": {
    "user_name": "Atharva",
    "address_user_as": "Sir",
    "home_location": "Garner, North Carolina",
    "timezone": "America/New_York"
  }
}
```

## Date And Time

Date and time support lives in:

```text
backend/tools/date_time.py
```

J.A.R.V.I.S includes the current local date, day, time, and timezone in its system prompt. Direct questions like "what time is it?" or "what day is it?" are answered from the backend without needing the model to guess.

## Weather Tool

Weather support lives in:

```text
backend/tools/weather.py
```

The tool uses Open-Meteo to fetch current conditions such as temperature, rain, humidity, cloud cover, pressure, wind speed, wind direction, and wind gusts.

## Tool Registry

Tool routing lives in:

```text
backend/tools/registry.py
```

The registry decides whether a user message should be handled by a tool before it goes to the model. It currently supports:

- `memory`: saves clear memory requests and answers directly
- `date_time`: answers date, day, and time questions directly
- `weather`: fetches live weather context, then passes that context to Ollama for a natural response

If no tool matches the message, J.A.R.V.I.S sends the message to Ollama normally.

## Useful Commands

Run the backend from inside `backend/`:

```powershell
cd backend
uvicorn main:app --reload
```

Build the frontend:

```powershell
cd frontend
npm run build
```

Preview the frontend production build:

```powershell
cd frontend
npm run preview
```

## Notes

- Ollama must be installed and running for chat responses to work.
- The default model is `qwen2.5:7b`.
- The default user timezone is `America/New_York`.
- The frontend expects the backend to be running on `http://127.0.0.1:8000`.
- Frontend dependencies are installed with `npm install` inside `frontend/`.
- Python dependencies are installed with `pip install -r requirements.txt` from the project root.
