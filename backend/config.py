import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

APP_NAME = "J.A.R.V.I.S"
APP_VERSION = "0.1.0"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

PLACEHOLDER_API_KEYS = {
    "your_api_key_here",
    "your_openai_api_key_here",
}
PLACEHOLDER_API_KEY_PARTS = ("your", "api_key", "here")


def has_valid_openai_api_key():
    if not OPENAI_API_KEY:
        return False

    api_key = OPENAI_API_KEY.strip()

    if api_key.lower() in PLACEHOLDER_API_KEYS:
        return False

    if any(part in api_key.lower() for part in PLACEHOLDER_API_KEY_PARTS):
        return False

    return api_key.startswith(("sk-", "sk-proj-"))
