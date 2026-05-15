import logging
import time

from instagrapi import Client

from .responder import Responder
from .seen_store import SeenStore

log = logging.getLogger(__name__)


def run_dm_listener(
    cl: Client,
    responder: Responder,
    seen: SeenStore,
    poll_interval: int,
    stop_event=None,
):
    """Loop infinito que monitora a inbox e responde DMs novas.

    Estratégia:
    - A cada `poll_interval` segundos, busca as threads pendentes (inbox).
    - Em cada thread, pega a última mensagem. Se foi enviada pelo outro
      usuário e ainda não foi processada, gera resposta via Claude e envia.
    - O ID da mensagem entra no `seen` store antes de responder, evitando
      duplicação mesmo se o envio falhar e for retentado.
    """
    me_id = cl.user_id
    log.info("DM listener iniciado (intervalo=%ss, account_id=%s)", poll_interval, me_id)

    while True:
        if stop_event is not None and stop_event.is_set():
            log.info("DM listener encerrado")
            return
        try:
            threads = cl.direct_threads(amount=20, selected_filter="unread") + cl.direct_pending_inbox()
            for thread in threads:
                _process_thread(cl, thread, responder, seen, me_id)
        except Exception:
            log.exception("Erro no loop de DMs — continuando")

        time.sleep(poll_interval)


def _process_thread(cl: Client, thread, responder: Responder, seen: SeenStore, me_id: int):
    if not thread.messages:
        return

    last = thread.messages[0]
    if str(last.user_id) == str(me_id):
        return
    if last.item_type != "text" or not last.text:
        return
    if seen.contains(last.id):
        return

    seen.add(last.id)

    sender = next((u for u in thread.users if str(u.pk) == str(last.user_id)), None)
    sender_username = sender.username if sender else None

    log.info("Nova DM de @%s: %s", sender_username, last.text[:80])

    try:
        reply_text = responder.reply(last.text, channel="dm", username=sender_username)
        if reply_text:
            cl.direct_send(reply_text, thread_ids=[thread.id])
            log.info("DM respondida para @%s: %s", sender_username, reply_text[:80])
    except Exception:
        log.exception("Falha ao responder DM %s", last.id)
