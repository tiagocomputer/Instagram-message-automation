import json
import threading
from pathlib import Path


class SeenStore:
    """Persistência simples em JSON dos IDs já processados.

    Thread-safe e durável: cada add() grava em disco para que reinícios
    não façam o sistema responder a mesma mensagem duas vezes.
    """

    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()
        self._ids: set[str] = self._load()

    def _load(self) -> set[str]:
        if not self.path.exists():
            return set()
        try:
            with self.path.open("r", encoding="utf-8") as f:
                return set(json.load(f))
        except (json.JSONDecodeError, OSError):
            return set()

    def _save(self):
        with self.path.open("w", encoding="utf-8") as f:
            json.dump(sorted(self._ids), f)

    def contains(self, id_: str) -> bool:
        with self._lock:
            return id_ in self._ids

    def add(self, id_: str):
        with self._lock:
            if id_ in self._ids:
                return
            self._ids.add(id_)
            self._save()
