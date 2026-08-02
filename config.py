
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")

# ── Groq ──────────────────────────────────────────────────────────────────────
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")

AVAILABLE_MODELS = {
    "llama-3.1-8b-instant": "Llama 3.1 8B Instant — Best balance (recommended)",
    "llama-3.1-70b-versatile": "Llama 3.1 70B Versatile — Higher quality, slightly slower",
    "mixtral-8x7b-32768": "Mixtral 8x7B — Great for long conversations",
    "gemma2-9b-it": "Gemma 2 9B — Lightweight & fast",
}

# ── Paths ─────────────────────────────────────────────────────────────────────
DATA_DIR   = ROOT / "data"
CHROMA_DIR = DATA_DIR / "chroma_db"
DB_PATH    = DATA_DIR / "kurukshetra.db"
CORPUS     = DATA_DIR / "mahabharata_corpus.txt"

# ── RAG ───────────────────────────────────────────────────────────────────────
EMBED_MODEL   = "all-MiniLM-L6-v2"
CHUNK_SIZE    = 400
CHUNK_OVERLAP = 60
TOP_K         = 3

# ── Agent ─────────────────────────────────────────────────────────────────────
MAX_HISTORY = 8
MAX_TOKENS  = 700
TEMPERATURE = 0.75


def validate_config() -> tuple:
    if not GROQ_API_KEY or GROQ_API_KEY == "gsk_your_actual_key_here":
        return False, (
            "GROQ_API_KEY not set.\n"
            "1. Go to https://console.groq.com\n"
            "2. Sign up free (no credit card)\n"
            "3. API Keys → Create API Key\n"
            "4. Paste it in your .env file: GROQ_API_KEY=gsk_..."
        )
    if not GROQ_API_KEY.startswith("gsk_"):
        return False, "GROQ_API_KEY looks wrong — Groq keys start with 'gsk_'"
    return True, ""
