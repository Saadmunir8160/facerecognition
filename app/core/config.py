from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
CAPTURES_DIR = BASE_DIR / "captures_web"
FACES_DIR = BASE_DIR / "detected_faces"
KNOWN_FACES_DIR = DATA_DIR / "known_faces"
DB_PATH = DATA_DIR / "face_system.db"

for folder in (DATA_DIR, CAPTURES_DIR, FACES_DIR, KNOWN_FACES_DIR):
    folder.mkdir(parents=True, exist_ok=True)

APP_TITLE = "FaceGuard Studio"
APP_VERSION = "1.0.0"
