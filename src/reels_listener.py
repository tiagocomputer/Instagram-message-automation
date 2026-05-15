import logging
import time

from instagrapi import Client

from .responder import Responder
from .seen_store import SeenStore

log = logging.getLogger(__name__)


def run_reels_listener(
    cl: Client,
    responder: Responder,
    seen: SeenStore,
    poll_interval: int,
    reels_to_monitor: int,
    stop_event=None,
):
    """Loop infinito que monitora comentários novos nos Reels da conta.

    Estratégia:
    - Lista os N posts mais recentes (filtrando para tipo Reels).
    - Para cada Reel, busca os comentários e responde aos que ainda
      não foram processados (e não foram feitos pelo próprio usuário).
    """
    me_id = cl.user_id
    log.info(
        "Reels listener iniciado (intervalo=%ss, reels_monitorados=%s)",
        poll_interval,
        reels_to_monitor,
    )

    while True:
        if stop_event is not None and stop_event.is_set():
            log.info("Reels listener encerrado")
            return
        try:
            medias = cl.user_medias(me_id, amount=reels_to_monitor)
            reels = [m for m in medias if getattr(m, "media_type", None) == 2 and getattr(m, "product_type", "") == "clips"]

            for reel in reels:
                _process_reel_comments(cl, reel, responder, seen, me_id)
        except Exception:
            log.exception("Erro no loop de Reels — continuando")

        time.sleep(poll_interval)


def _process_reel_comments(cl: Client, reel, responder: Responder, seen: SeenStore, me_id: int):
    try:
        comments = cl.media_comments(reel.id, amount=50)
    except Exception:
        log.exception("Falha ao buscar comentários do reel %s", reel.id)
        return

    for comment in comments:
        comment_id = str(comment.pk)
        if seen.contains(comment_id):
            continue
        if str(comment.user.pk) == str(me_id):
            seen.add(comment_id)
            continue
        if not comment.text:
            seen.add(comment_id)
            continue

        seen.add(comment_id)

        username = comment.user.username
        log.info("Novo comentário em reel %s de @%s: %s", reel.code, username, comment.text[:80])

        try:
            reply_text = responder.reply(comment.text, channel="comment", username=username)
            if reply_text:
                cl.media_comment(reel.id, f"@{username} {reply_text}", replied_to_comment_id=comment.pk)
                log.info("Comentário respondido para @%s: %s", username, reply_text[:80])
        except Exception:
            log.exception("Falha ao responder comentário %s", comment_id)
