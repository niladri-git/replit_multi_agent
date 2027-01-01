import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

DATA_DIR = Path(os.getenv("DATA_DIR", str(PROJECT_ROOT / "data")))
DATA_DIR.mkdir(parents=True, exist_ok=True)
WEATHER_RECORDS_FILE = Path(os.getenv("WEATHER_RECORDS_FILE", str(DATA_DIR / "weather_records.json")))
if not WEATHER_RECORDS_FILE.is_absolute():
    WEATHER_RECORDS_FILE = PROJECT_ROOT / WEATHER_RECORDS_FILE
WEATHER_RECORDS_FILE.parent.mkdir(parents=True, exist_ok=True)

APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT = int(os.getenv("PORT", os.getenv("APP_PORT", "8000")))
INTERNAL_BASE_URL = os.getenv("INTERNAL_BASE_URL", f"http://127.0.0.1:{APP_PORT}").rstrip("/")

GITHUB_OWNER = os.getenv("GITHUB_OWNER", "")
GITHUB_REPO = os.getenv("GITHUB_REPO", "")
GITHUB_BRANCH = os.getenv("GITHUB_BRANCH", "main")
GITHUB_TOKEN = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN", "")
GITHUB_FILE_PATH = os.getenv("GITHUB_FILE_PATH", "weather_records.json")
GITHUB_MCP_URL = os.getenv("GITHUB_MCP_URL", "https://api.githubcopilot.com/mcp/")
