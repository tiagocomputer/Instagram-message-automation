import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent.parent.resolve()
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

SEEN_DMS_FILE = DATA_DIR / "webhook_seen_dms.json"
SEEN_COMMENTS_FILE = DATA_DIR / "webhook_seen_comments.json"

META_APP_ID = os.getenv("META_APP_ID")
META_APP_SECRET = os.getenv("META_APP_SECRET")
META_VERIFY_TOKEN = os.getenv("META_VERIFY_TOKEN")
META_PAGE_ACCESS_TOKEN = os.getenv("META_PAGE_ACCESS_TOKEN")
IG_BUSINESS_ACCOUNT_ID = os.getenv("IG_BUSINESS_ACCOUNT_ID")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-4-7")
BRAND_PERSONA = os.getenv(
    "BRAND_PERSONA",
    "Sou o assistente automatizado desta conta. Respondo de forma simpática, breve e direta.",
)

WEBHOOK_PORT = int(os.getenv("WEBHOOK_PORT", "8000"))

GRAPH_API_VERSION = "v21.0"
GRAPH_BASE_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}"


def validate():
    missing = [
        name
        for name, value in [
            ("META_APP_SECRET", META_APP_SECRET),
            ("META_VERIFY_TOKEN", META_VERIFY_TOKEN),
            ("META_PAGE_ACCESS_TOKEN", META_PAGE_ACCESS_TOKEN),
            ("IG_BUSINESS_ACCOUNT_ID", IG_BUSINESS_ACCOUNT_ID),
            ("ANTHROPIC_API_KEY", ANTHROPIC_API_KEY),
        ]
        if not value
    ]
    if missing:
        raise RuntimeError(
            f"Variáveis de ambiente obrigatórias faltando: {', '.join(missing)}. "
            f"Veja .env.example."
        )
