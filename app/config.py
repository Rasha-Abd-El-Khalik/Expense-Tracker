import os
from pathlib import Path
from dotenv import load_dotenv
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(os.path.join(BASE_DIR, '.env'))
GEMINI_API_KEY=os.getenv('GEMINI_API_KEY')
GEMINI_MODEL_ID=os.getenv('GEMINI_MODEL_ID')
if not GEMINI_API_KEY or not GEMINI_MODEL_ID:
    raise ValueError("GEMINI_API_KEY and GEMINI_MODEL_ID must be set in the .env file.")

DATA_PATH = BASE_DIR / "data" / "expenses.csv"
MAX_RETRIES = 5
TIMEOUT_SECONDS = 60

