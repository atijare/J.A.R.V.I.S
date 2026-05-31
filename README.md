# J.A.R.V.I.S

Python-based JARVIS assistant project.

## Project Structure

```text
.
+-- backend/
|   +-- agents/
|   |   +-- jarvis_agent.py
|   +-- memory/
|   |   +-- memory_manager.py
|   |   +-- memory.json
|   +-- tools/
|   |   +-- weather.py
|   +-- voice/
|   +-- config.py
|   +-- main.py
|   +-- requirements.txt
|   +-- .env
+-- frontend/
|   +-- src/
|   +-- index.html
|   +-- package.json
+-- docs/
+-- tests/
+-- .gitignore
+-- README.md
+-- requirements.txt
```

## Run Backend

Install Ollama and pull the local Qwen model:

```powershell
ollama pull qwen2.5:7b
```

From the project root:

```powershell
uvicorn backend.main:app --reload
```

From inside `backend/`:

```powershell
uvicorn main:app --reload
```

Optional `backend/.env` settings:

```text
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen2.5:7b
WEATHER_API_URL=https://api.open-meteo.com/v1/forecast
```

## Run Frontend

From inside `frontend/`:

```powershell
npm install
npm run dev
```

Then open:

```text
http://127.0.0.1:5173
```

## Memory

JARVIS uses `backend/memory/memory.json` for local user memory. The first seeded facts are:

```json
{
  "user_name": "Atharva",
  "address_user_as": "Sir",
  "home_location": "Garner, North Carolina"
}
```

## Tools

JARVIS tools live in `backend/tools/`. The first tool is `weather.py`, which uses Open-Meteo for current conditions including temperature, rain, humidity, cloud cover, and wind.
