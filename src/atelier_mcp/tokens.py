from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import time
from dataclasses import dataclass
from typing import Any


def payload_digest(action: str, payload: dict[str, Any]) -> str:
    body = json.dumps({"action": action, "payload": payload}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode()).hexdigest()


@dataclass
class Pending:
    token: str
    action: str
    digest: str
    preview: dict[str, Any]
    expires_at: float
    used: bool = False


class TokenError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class TokenGate:
    def __init__(self, ttl: float = 120.0) -> None:
        self.ttl = ttl
        self._secret = os.urandom(32)
        self._pending: dict[str, Pending] = {}

    def issue(self, action: str, digest: str, preview: dict[str, Any]) -> Pending:
        raw = secrets.token_urlsafe(24)
        mac = hmac.new(self._secret, f"{raw}:{digest}".encode(), hashlib.sha256).hexdigest()[:16]
        token = f"atel-{raw}-{mac}"
        pending = Pending(token, action, digest, preview, time.time() + self.ttl)
        self._pending[token] = pending
        return pending

    def consume(self, token: str, action: str, digest: str) -> Pending:
        pending = self._pending.get(token)
        if pending is None:
            raise TokenError("unknown_token", "Token is unknown. Request a new preview.")
        if pending.used:
            raise TokenError("token_used", "Token already used.")
        if time.time() > pending.expires_at:
            pending.used = True
            raise TokenError("token_expired", "Token expired.")
        if pending.action != action:
            raise TokenError("token_action_mismatch", f"Token issued for '{pending.action}'.")
        if not _consteq(pending.digest, digest):
            raise TokenError("token_payload_mismatch", "Token bound to a different job or pass.")
        pending.used = True
        return pending


def _consteq(a: str, b: str) -> bool:
    if len(a) != len(b):
        return False
    acc = 0
    for x, y in zip(a.encode(), b.encode()):
        acc |= x ^ y
    return acc == 0
