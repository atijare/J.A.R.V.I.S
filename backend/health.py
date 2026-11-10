import os
from pathlib import Path

import httpx

try:
    from backend.config import (
        APP_NAME,
        APP_VERSION,
        OLLAMA_BASE_URL,
        OLLAMA_MODEL,
        USER_TIMEZONE,
        WEATHER_API_URL,
    )
    from backend.memory.memory_manager import MemoryManager
except ModuleNotFoundError as exc:
    if exc.name != "backend":
        raise
    from config import (
        APP_NAME,
        APP_VERSION,
        OLLAMA_BASE_URL,
        OLLAMA_MODEL,
        USER_TIMEZONE,
        WEATHER_API_URL,
    )
    from memory.memory_manager import MemoryManager


REGISTERED_TOOLS = ("memory", "date_time", "weather")


def build_health_report(memory=None):
    memory_manager = memory or MemoryManager()

    return {
        "app": {
            "name": APP_NAME,
            "version": APP_VERSION,
        },
        "backend": {
            "status": "online",
        },
        "ollama": _check_ollama(),
        "memory": _check_memory(memory_manager),
        "tools": {
            "status": "available",
            "registered": list(REGISTERED_TOOLS),
        },
        "timezone": {
            "configured": USER_TIMEZONE,
        },
        "weather": {
            "status": "configured" if WEATHER_API_URL else "not_configured",
            "api_url": WEATHER_API_URL,
        },
    }


def _check_ollama():
    base_url = OLLAMA_BASE_URL.rstrip("/")

    try:
        response = httpx.get(f"{base_url}/api/tags", timeout=2)
        response.raise_for_status()
    except httpx.ConnectError:
        return {
            "status": "offline",
            "base_url": base_url,
            "model": OLLAMA_MODEL,
            "model_available": False,
            "error": "could_not_connect",
        }
    except httpx.TimeoutException:
        return {
            "status": "timeout",
            "base_url": base_url,
            "model": OLLAMA_MODEL,
            "model_available": False,
            "error": "request_timed_out",
        }
    except httpx.HTTPStatusError as exc:
        return {
            "status": "error",
            "base_url": base_url,
            "model": OLLAMA_MODEL,
            "model_available": False,
            "error": f"http_{exc.response.status_code}",
        }
    except httpx.HTTPError:
        return {
            "status": "error",
            "base_url": base_url,
            "model": OLLAMA_MODEL,
            "model_available": False,
            "error": "request_failed",
        }

    models = response.json().get("models", [])
    model_names = {model.get("name") for model in models}
    model_available = OLLAMA_MODEL in model_names

    return {
        "status": "online",
        "base_url": base_url,
        "model": OLLAMA_MODEL,
        "model_available": model_available,
        "available_models": sorted(model_name for model_name in model_names if model_name),
    }


def _check_memory(memory_manager):
    if hasattr(memory_manager, "session"):
        return {
            "status": "available",
            "storage": "supabase",
            "fact_count": len(memory_manager.list_facts()),
        }
    try:
        facts = memory_manager.memory.get("facts", {})
        memory_path = Path(memory_manager.memory_path)
        writable = _is_directory_writable(memory_path.parent)

        return {
            "status": "available" if writable else "read_only",
            "path": str(memory_path),
            "fact_count": len(facts),
            "writable": writable,
        }
    except (OSError, ValueError, TypeError):
        return {
            "status": "error",
            "path": str(memory_manager.memory_path),
            "fact_count": 0,
            "writable": False,
        }


def _is_directory_writable(directory):
    return directory.exists() and directory.is_dir() and os.access(directory, os.W_OK)
