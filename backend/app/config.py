from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent
load_dotenv(BACKEND_DIR / ".env")

DATA_DIR = Path(os.getenv("DATA_DIR", str(PROJECT_DIR / "data"))).resolve()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5-mini")
USE_LLM = os.getenv("USE_LLM", "true").lower() in {"1", "true", "yes"}
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
APP_DATE = os.getenv("APP_DATE", "2026-07-18")
INPUT_COST_PER_1M = float(os.getenv("INPUT_COST_PER_1M", "0"))
OUTPUT_COST_PER_1M = float(os.getenv("OUTPUT_COST_PER_1M", "0"))
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]
