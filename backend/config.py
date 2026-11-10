from pathlib import Path
import os

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

APP_NAME = "J.A.R.V.I.S"
APP_VERSION = "0.1.0"
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_PUBLISHABLE_KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY", "")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
WEATHER_API_URL = os.getenv("WEATHER_API_URL", "https://api.open-meteo.com/v1/forecast")
USER_TIMEZONE = os.getenv("USER_TIMEZONE", "America/New_York")
_conversation_db_path = Path(
    os.getenv("CONVERSATION_DB_PATH", BASE_DIR / "data" / "jarvis.db")
)
CONVERSATION_DB_PATH = (
    _conversation_db_path
    if _conversation_db_path.is_absolute()
    else BASE_DIR / _conversation_db_path
)
HISTORY_MAX_MESSAGES = int(os.getenv("HISTORY_MAX_MESSAGES", "20"))
PROJECT_CONTEXT_MAX_MESSAGES = int(os.getenv("PROJECT_CONTEXT_MAX_MESSAGES", "30"))
