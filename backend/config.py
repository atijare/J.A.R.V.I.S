import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

APP_NAME = "J.A.R.V.I.S"
APP_VERSION = "0.1.0"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
