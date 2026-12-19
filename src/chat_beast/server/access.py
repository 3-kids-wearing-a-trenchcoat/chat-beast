"""Refuses requests that a browser sends on behalf of another website (ADR 0012)."""

import logging
from urllib.parse import urlsplit

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

LOCAL_NAMES = {"localhost", "127.0.0.1", "::1"}

logger = logging.getLogger(__name__)


def refusal(headers: Headers) -> str | None:
    """Why a request with these headers is refused, or None if it's allowed.

    Only browsers send `Sec-Fetch-Site` and `Origin`, so bots pass without them.
    """
    host = headers.get("host", "")
    try:
        name = urlsplit(f"//{host}").hostname
    except ValueError:
        name = None
    if name not in LOCAL_NAMES:
        return "requests must be addressed to localhost"
    if headers.get("sec-fetch-site", "none") not in {"none", "same-origin"}:
        return "requests from other websites aren't allowed"
    if headers.get("origin", f"http://{host}") != f"http://{host}":
        return "requests from other websites aren't allowed"
    return None


class LocalOnly:
    """Middleware that applies the checks to every request and WebSocket."""

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in {"http", "websocket"}:
            reason = refusal(Headers(scope=scope))
            if reason:
                logger.warning("Refused a request to %.100r: %s", scope["path"], reason)
            if reason and scope["type"] == "websocket":
                await send({"type": "websocket.close", "code": 1008, "reason": reason})
                return
            if reason:
                response = JSONResponse({"status": "refused", "reason": reason}, status_code=403)
                await response(scope, receive, send)
                return
        await self._app(scope, receive, send)
