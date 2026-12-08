import os
import sys
from pathlib import Path

# Ensure backend directory and project root are in sys.path
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from app.config import get_config

config = get_config()
app = create_app(config)

if __name__ == "__main__":
    print(f"Starting Clinical Documentation & ICD-10 Coding Assistant Backend on {config.BACKEND_HOST}:{config.BACKEND_PORT}...")
    use_reloader = os.getenv("FLASK_USE_RELOADER", "false").lower() in ("true", "1")
    app.run(
        host=config.BACKEND_HOST,
        port=config.BACKEND_PORT,
        debug=config.DEBUG,
        use_reloader=use_reloader
    )
