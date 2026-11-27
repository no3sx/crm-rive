"""Frein aux essais de mot de passe : après trop d'échecs, une adresse IP doit patienter.

En mémoire : suffisant pour un serveur à un seul processus. Le blocage porte sur l'adresse IP
et non sur le compte, pour qu'un attaquant ne puisse pas verrouiller le propriétaire.
"""

import time
from collections import deque
from collections.abc import Mapping

MAX_FAILURES = 8
WINDOW_SECONDS = 15 * 60
_MAX_TRACKED_ADDRESSES = 10_000


class LoginGuard:
    def __init__(self) -> None:
        self._failures: dict[str, deque[float]] = {}

    def _recent(self, address: str, now: float) -> deque[float]:
        failures = self._failures.get(address)
        if failures is None:
            return deque()
        while failures and failures[0] <= now - WINDOW_SECONDS:
            failures.popleft()
        if not failures:
            del self._failures[address]
        return failures

    def seconds_to_wait(self, address: str, now: float | None = None) -> int:
        """0 si l'adresse peut essayer ; sinon le nombre de secondes avant le prochain essai."""
        current = time.monotonic() if now is None else now
        failures = self._recent(address, current)
        if len(failures) < MAX_FAILURES:
            return 0
        return max(1, int(failures[0] + WINDOW_SECONDS - current) + 1)

    def record_failure(self, address: str, now: float | None = None) -> None:
        current = time.monotonic() if now is None else now
        if address not in self._failures and len(self._failures) >= _MAX_TRACKED_ADDRESSES:
            self._failures.clear()  # garde-fou mémoire face à un balayage massif
        self._failures.setdefault(address, deque()).append(current)

    def record_success(self, address: str) -> None:
        self._failures.pop(address, None)

    def reset(self) -> None:
        self._failures.clear()


login_guard = LoginGuard()


def client_address(headers: Mapping[str, str], peer: str | None, *, trust_forwarded: bool) -> str:
    """Adresse IP du visiteur.

    Derrière Vercel, la connexion vient de Vercel : l'adresse réelle est dans `x-real-ip` ou
    `x-forwarded-for`, que Vercel réécrit (le visiteur ne peut pas les falsifier). Ailleurs, ces
    en-têtes sont ignorés : n'importe qui pourrait les inventer.
    """
    if trust_forwarded:
        forwarded = headers.get("x-real-ip") or headers.get("x-forwarded-for", "").split(",")[0]
        if forwarded.strip():
            return forwarded.strip()
    return peer or "inconnue"
