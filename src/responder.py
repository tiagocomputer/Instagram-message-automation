import logging
from typing import Literal

import anthropic

log = logging.getLogger(__name__)

Channel = Literal["dm", "comment"]

_SYSTEM_TEMPLATE = """Você é o assistente automatizado de uma conta do Instagram.

Persona/instruções da marca:
{persona}

Regras absolutas:
1. Detecte o idioma da mensagem do usuário e responda EXCLUSIVAMENTE no mesmo idioma. Se vier em português, responda em português. Se vier em inglês, em inglês. Espanhol, espanhol. E assim por diante.
2. Seja breve e natural. Direct messages podem ter até 2-3 frases curtas. Comentários públicos em Reels devem ter no máximo 1-2 frases.
3. Nunca diga "sou uma IA" ou "sou um bot" a menos que seja perguntado diretamente.
4. Não invente promoções, preços, links, prazos ou políticas que não estejam na persona acima.
5. Se a mensagem for ofensiva, spam, ou completamente fora de contexto, responda de forma neutra e curta (ex.: agradecer e encerrar) — não engaje no conflito.
6. Se a mensagem for uma pergunta que você não consegue responder com a informação que tem, diga educadamente que um humano vai responder em breve, no idioma do usuário.
7. Não use hashtags. Use no máximo um emoji por resposta, e só se combinar com o tom.
8. Responda APENAS com o texto da resposta — sem prefixos como "Resposta:", sem aspas, sem formatação markdown."""


def build_system_prompt(persona: str) -> str:
    return _SYSTEM_TEMPLATE.format(persona=persona.strip())


class Responder:
    """Gera respostas via Claude, com detecção de idioma e prompt caching."""

    def __init__(self, api_key: str, model: str, persona: str):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.system_prompt = build_system_prompt(persona)

    def reply(self, user_message: str, channel: Channel, username: str | None = None) -> str:
        context = (
            "Canal: mensagem direta (DM) privada."
            if channel == "dm"
            else "Canal: comentário público em um Reels."
        )
        if username:
            context += f" Usuário: @{username}."

        user_content = f"{context}\n\nMensagem recebida:\n{user_message}"

        response = self.client.messages.create(
            model=self.model,
            max_tokens=400,
            system=[
                {
                    "type": "text",
                    "text": self.system_prompt,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_content}],
        )

        text = "".join(block.text for block in response.content if block.type == "text").strip()
        log.debug(
            "Claude usage: input=%s cached=%s output=%s",
            response.usage.input_tokens,
            response.usage.cache_read_input_tokens,
            response.usage.output_tokens,
        )
        return text
