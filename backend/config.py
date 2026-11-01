from pathlib import Path
import os

PROJECT_ROOT = Path(os.environ.get("ACADEMY_PROJECT_ROOT", Path(__file__).resolve().parents[1]))
# Installed applications keep replaceable resources separate from learner files.
# Existing source installations and Cloudflare retain their original defaults.
APP_ROOT = Path(os.environ.get("ACADEMY_APP_ROOT", PROJECT_ROOT))
DATA_ROOT = Path(os.environ.get("ACADEMY_DATA_ROOT", PROJECT_ROOT))
CONTENT_DIR = APP_ROOT / "content"
FRONTEND_DIR = APP_ROOT / "frontend"
DATABASE_PATH = DATA_ROOT / "database" / "academy.db"
LEARNER_WORKSPACE = DATA_ROOT / "workspace"
HOST = "127.0.0.1"
PORT = 8000
