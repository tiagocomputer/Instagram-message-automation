import logging
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request

from src.responder import Responder
from src.seen_store import SeenStore

from . import config
from .graph_client import GraphClient
from .processor import EventProcessor
from .signature import verify_signature

log = logging.getLogger(__name__)

_state: dict = {}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    config.validate()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    responder = Responder(
        api_key=config.ANTHROPIC_API_KEY,
        model=config.CLAUDE_MODEL,
        persona=config.BRAND_PERSONA,
    )
    graph = GraphClient(
        base_url=config.GRAPH_BASE_URL,
        page_access_token=config.META_PAGE_ACCESS_TOKEN,
        ig_business_id=config.IG_BUSINESS_ACCOUNT_ID,
    )
    processor = EventProcessor(
        responder=responder,
        graph=graph,
        ig_business_id=config.IG_BUSINESS_ACCOUNT_ID,
        dm_seen=SeenStore(config.SEEN_DMS_FILE),
        comments_seen=SeenStore(config.SEEN_COMMENTS_FILE),
    )

    _state["processor"] = processor
    _state["graph"] = graph
    log.info("Webhook server pronto (IG business id=%s)", config.IG_BUSINESS_ACCOUNT_ID)
    try:
        yield
    finally:
        await graph.aclose()


app = FastAPI(lifespan=lifespan)


@app.get("/webhook")
async def verify(request: Request):
    """Verificação inicial da Meta.

    Quando você cadastra a URL do webhook no painel da Meta, ela faz GET
    com hub.mode=subscribe, hub.verify_token e hub.challenge. Devolvemos
    o challenge se o token bater com o nosso META_VERIFY_TOKEN.
    """
    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if mode == "subscribe" and token == config.META_VERIFY_TOKEN:
        log.info("Verificação do webhook aprovada")
        return int(challenge) if challenge and challenge.isdigit() else challenge

    log.warning("Verificação do webhook recusada (token incorreto)")
    raise HTTPException(status_code=403, detail="verify token mismatch")


@app.post("/webhook")
async def receive(request: Request, background: BackgroundTasks):
    """Recebe eventos da Meta (DM, comentários, menções).

    Validamos assinatura, devolvemos 200 imediatamente e processamos em
    background — a Meta exige resposta em <20s, e ela retenta se demorar.
    """
    raw = await request.body()
    signature = request.headers.get("x-hub-signature-256")
    if not verify_signature(config.META_APP_SECRET, signature, raw):
        log.warning("Assinatura inválida — rejeitando requisição")
        raise HTTPException(status_code=403, detail="invalid signature")

    payload = await request.json()
    log.debug("Evento recebido: %s", payload)

    processor: EventProcessor = _state["processor"]
    background.add_task(processor.process, payload)
    return {"status": "ok"}


@app.get("/health")
async def health():
    return {"status": "ok"}
