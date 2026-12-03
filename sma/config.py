import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env", override=False)
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")
MODE = os.getenv("LLM_MODE", "gemini")
MAX_STEPS = int(os.getenv("MAX_STEPS", "8"))
TASK_TIMEOUT = float(os.getenv("TASK_TIMEOUT", "240"))
