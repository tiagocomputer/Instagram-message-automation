import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent.resolve()
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

SESSION_FILE = DATA_DIR / "ig_session.json"
SEEN_DMS_FILE = DATA_DIR / "seen_dms.json"
SEEN_COMMENTS_FILE = DATA_DIR / "seen_comments.json"

IG_USERNAME = os.getenv("IG_USERNAME")
IG_PASSWORD = os.getenv("IG_PASSWORD")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

BRAND_PERSONA = os.getenv(
    "BRAND_PERSONA",
    "Sou o assistente automatizado desta conta. Respondo de forma simpática, breve e direta.",
)

DM_POLL_INTERVAL = int(os.getenv("DM_POLL_INTERVAL", "5"))
REELS_POLL_INTERVAL = int(os.getenv("REELS_POLL_INTERVAL", "30"))
REELS_TO_MONITOR = int(os.getenv("REELS_TO_MONITOR", "10"))

CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-4-7")


def validate():
    missing = [
        name
        for name, value in [
            ("IG_USERNAME", IG_USERNAME),
            ("IG_PASSWORD", IG_PASSWORD),
            ("ANTHROPIC_API_KEY", ANTHROPIC_API_KEY),
        ]
        if not value
    ]
    if missing:
        raise RuntimeError(
            f"Variáveis de ambiente obrigatórias faltando: {', '.join(missing)}. "
            f"Copie .env.example para .env e preencha."
        )
