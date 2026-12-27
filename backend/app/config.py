
import os
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]

# Local development configuration.
# Deployment environment variables take priority.
load_dotenv(BACKEND_DIR / ".env", override=False)

APP_NAME = os.getenv("APP_NAME", "Twiggy Genie")
DEBUG = os.getenv("DEBUG", "False").lower() == "true"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)
