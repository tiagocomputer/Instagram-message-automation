import asyncio
import logging
from typing import Any

from src.responder import Responder
from src.seen_store import SeenStore

from .graph_client import GraphClient

log = logging.getLogger(__name__)


class EventProcessor:
    """Processa eventos do webhook do Instagram.

    O webhook da Meta entrega tanto DMs (entry[].messaging) quanto
    comentários em mídias (entry[].changes com field='comments').
    Aqui a gente roteia, deduplica e dispara a resposta via Claude.
    """

    def __init__(
        self,
        responder: Responder,
        graph: GraphClient,
        ig_business_id: str,
        dm_seen: SeenStore,
        comments_seen: SeenStore,
    ):
        self.responder = responder
        self.graph = graph
        self.ig_business_id = ig_business_id
        self.dm_seen = dm_seen
        self.comments_seen = comments_seen

    async def process(self, payload: dict[str, Any]):
        if payload.get("object") != "instagram":
            log.debug("Ignorando payload non-instagram: object=%s", payload.get("object"))
            return

        for entry in payload.get("entry", []):
            tasks = []
            for msg in entry.get("messaging", []) or []:
                tasks.append(self._handle_dm(msg))
            for change in entry.get("changes", []) or []:
                if change.get("field") == "comments":
                    tasks.append(self._handle_comment(change.get("value", {})))
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)

    async def _handle_dm(self, msg: dict[str, Any]):
        sender_id = msg.get("sender", {}).get("id")
        recipient_id = msg.get("recipient", {}).get("id")
        message = msg.get("message") or {}
        mid = message.get("mid")
        text = message.get("text")

        if not sender_id or not mid:
            return
        if str(sender_id) == str(self.ig_business_id):
            # Echo do nosso próprio envio — ignorar.
            return
        if message.get("is_echo"):
            return
        if not text:
            log.info("DM sem texto (mid=%s) — ignorada", mid)
            return
        if self.dm_seen.contains(mid):
            return

        self.dm_seen.add(mid)

        username = await self.graph.get_username(sender_id)
        log.info("DM recebida de @%s (igsid=%s): %s", username, sender_id, text[:80])

        try:
            reply_text = await asyncio.to_thread(
                self.responder.reply, text, "dm", username
            )
            if reply_text:
                await self.graph.send_dm(sender_id, reply_text)
                log.info("DM respondida para @%s: %s", username, reply_text[:80])
        except Exception:
            log.exception("Falha ao responder DM mid=%s", mid)

    async def _handle_comment(self, value: dict[str, Any]):
        comment_id = value.get("id")
        text = value.get("text")
        from_obj = value.get("from") or {}
        author_id = from_obj.get("id")
        username = from_obj.get("username")

        if not comment_id or not text:
            return
        if str(author_id) == str(self.ig_business_id):
            self.comments_seen.add(comment_id)
            return
        if self.comments_seen.contains(comment_id):
            return

        self.comments_seen.add(comment_id)
        log.info("Comentário recebido de @%s (id=%s): %s", username, comment_id, text[:80])

        try:
            reply_text = await asyncio.to_thread(
                self.responder.reply, text, "comment", username
            )
            if reply_text:
                final = f"@{username} {reply_text}" if username else reply_text
                await self.graph.reply_comment(comment_id, final)
                log.info("Comentário respondido para @%s: %s", username, reply_text[:80])
        except Exception:
            log.exception("Falha ao responder comentário id=%s", comment_id)
