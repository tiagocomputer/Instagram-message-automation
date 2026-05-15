import argparse
import logging
import signal
import sys
import threading

import config
from src.dm_listener import run_dm_listener
from src.instagram_client import login
from src.reels_listener import run_reels_listener
from src.responder import Responder
from src.seen_store import SeenStore


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def main():
    parser = argparse.ArgumentParser(description="Instagram message automation")
    parser.add_argument("--dm-only", action="store_true", help="Roda apenas o listener de DMs")
    parser.add_argument("--reels-only", action="store_true", help="Roda apenas o listener de comentarios de Reels")
    args = parser.parse_args()

    setup_logging()
    log = logging.getLogger("main")

    config.validate()

    log.info("Fazendo login no Instagram como %s", config.IG_USERNAME)
    cl = login(config.IG_USERNAME, config.IG_PASSWORD, config.SESSION_FILE)

    responder = Responder(
        api_key=config.ANTHROPIC_API_KEY,
        model=config.CLAUDE_MODEL,
        persona=config.BRAND_PERSONA,
    )

    dm_seen = SeenStore(config.SEEN_DMS_FILE)
    comments_seen = SeenStore(config.SEEN_COMMENTS_FILE)

    stop_event = threading.Event()

    def _handle_signal(signum, _frame):
        log.info("Sinal %s recebido — parando listeners", signum)
        stop_event.set()

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    threads = []

    if not args.reels_only:
        t = threading.Thread(
            target=run_dm_listener,
            args=(cl, responder, dm_seen, config.DM_POLL_INTERVAL, stop_event),
            name="dm-listener",
            daemon=True,
        )
        t.start()
        threads.append(t)

    if not args.dm_only:
        t = threading.Thread(
            target=run_reels_listener,
            args=(
                cl,
                responder,
                comments_seen,
                config.REELS_POLL_INTERVAL,
                config.REELS_TO_MONITOR,
                stop_event,
            ),
            name="reels-listener",
            daemon=True,
        )
        t.start()
        threads.append(t)

    if not threads:
        log.error("Nenhum listener selecionado (use sem flags ou apenas uma delas)")
        sys.exit(1)

    try:
        while not stop_event.is_set():
            stop_event.wait(timeout=1)
    finally:
        log.info("Encerrando")


if __name__ == "__main__":
    main()
