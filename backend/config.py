import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq


# Load environment variables from `backend/.env` if present.
# Safe to call multiple times.
_backend_dir = Path(__file__).resolve().parent
load_dotenv(_backend_dir / ".env")


def get_env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def get_groq_client() -> Groq:
    api_key = get_env("GROQ_API_KEY")
    if not api_key:
        # Raise a clear error early; FastAPI will surface this message.
        raise RuntimeError("Missing GROQ_API_KEY. Put it in backend/.env or set it as an env var.")
    return Groq(api_key=api_key)

