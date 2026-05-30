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

From the project root:

```powershell
uvicorn backend.main:app --reload
```

From inside `backend/`:

```powershell
uvicorn main:app --reload
```
