from __future__ import annotations

import shutil
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BACKEND_DIR.parent
SOURCE = PROJECT_DIR / "seed_data"
TARGET = PROJECT_DIR / "data"

for source_file in SOURCE.iterdir():
    if source_file.is_file():
        shutil.copy2(source_file, TARGET / source_file.name)

print(f"Reset {TARGET} from {SOURCE}")
