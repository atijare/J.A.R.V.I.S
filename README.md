# J.A.R.V.I.S

Python-based JARVIS assistant project.

## Project Structure

```text
.
+-- backend/
|   +-- agents/
|   |   +-- jarvis_agent.py
|   +-- memory/
|   +-- tools/
|   +-- voice/
|   +-- config.py
|   +-- main.py
|   +-- requirements.txt
|   +-- .env
+-- frontend/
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
```
