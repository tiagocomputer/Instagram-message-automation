import logging

import httpx

log = logging.getLogger(__name__)


class GraphClient:
    """Cliente fino para a Instagram Graph API.

    Cobre as três operações que precisamos:
      - enviar DM (POST /me/messages)
      - responder comentário em Reels/post (POST /{comment-id}/replies)
      - buscar username a partir do Instagram-scoped User ID (GET /{igsid})
    """

    def __init__(self, base_url: str, page_access_token: str, ig_business_id: str):
        self.base_url = base_url.rstrip("/")
        self.token = page_access_token
        self.ig_business_id = ig_business_id
        self._http = httpx.AsyncClient(timeout=15.0)

    async def aclose(self):
        await self._http.aclose()

    async def send_dm(self, recipient_id: str, text: str) -> dict:
        url = f"{self.base_url}/{self.ig_business_id}/messages"
        payload = {
            "recipient": {"id": recipient_id},
            "message": {"text": text},
        }
        params = {"access_token": self.token}
        resp = await self._http.post(url, params=params, json=payload)
        resp.raise_for_status()
        return resp.json()

    async def reply_comment(self, comment_id: str, text: str) -> dict:
        url = f"{self.base_url}/{comment_id}/replies"
        params = {"access_token": self.token, "message": text}
        resp = await self._http.post(url, params=params)
        resp.raise_for_status()
        return resp.json()

    async def get_username(self, ig_scoped_user_id: str) -> str | None:
        """Resolve username a partir do Instagram-scoped User ID (IGSID).

        Pode falhar se o usuário tiver bloqueado descoberta — retorna None
        em vez de propagar o erro.
        """
        url = f"{self.base_url}/{ig_scoped_user_id}"
        params = {"access_token": self.token, "fields": "username,name"}
        try:
            resp = await self._http.get(url, params=params)
            resp.raise_for_status()
            return resp.json().get("username")
        except httpx.HTTPError as e:
            log.warning("Falha ao buscar username de %s: %s", ig_scoped_user_id, e)
            return None
