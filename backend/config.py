from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONTENT_DIR = PROJECT_ROOT / "content"
FRONTEND_DIR = PROJECT_ROOT / "frontend"
DATABASE_PATH = PROJECT_ROOT / "database" / "academy.db"
LEARNER_WORKSPACE = PROJECT_ROOT / "workspace"
HOST = "127.0.0.1"
PORT = 8000
