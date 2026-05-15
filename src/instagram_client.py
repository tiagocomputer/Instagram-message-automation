import logging
from pathlib import Path

from instagrapi import Client
from instagrapi.exceptions import LoginRequired

log = logging.getLogger(__name__)


def login(username: str, password: str, session_file: Path) -> Client:
    """Faz login no Instagram, reusando a sessão em disco quando possível.

    A primeira vez faz login com usuário/senha e salva o `settings` em
    `session_file`. Execuções seguintes carregam o settings para evitar
    novo login (o Instagram costuma marcar logins repetidos como suspeitos).
    """
    cl = Client()

    if session_file.exists():
        try:
            cl.load_settings(session_file)
            cl.login(username, password)
            cl.get_timeline_feed()
            log.info("Sessão restaurada para %s", username)
            return cl
        except LoginRequired:
            log.warning("Sessão expirou, fazendo login completo")
            cl = Client()

    cl.login(username, password)
    cl.dump_settings(session_file)
    log.info("Login realizado e sessão salva para %s", username)
    return cl
