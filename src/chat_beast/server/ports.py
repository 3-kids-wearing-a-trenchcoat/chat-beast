"""The local port that Chat Beast listens on (ADR 0048)."""

import errno
import logging
import socket
from itertools import chain

LOWEST, HIGHEST = 1024, 65535
MIX_IT_UP = 8911
BLOCKED = frozenset(
    {1719, 1720, 1723, 2049, 3659, 4045, 4190, 5060, 5061, 6000, 6566, *range(6665, 6670)}
    | {6679, 6697, 10080}
)
"""Browsers, and so OBS, refuse to open these (https://fetch.spec.whatwg.org/#port-blocking)."""

logger = logging.getLogger(__name__)


class PortTaken(Exception):
    """The port can't be used, usually because another program does."""

    def __init__(self, port: int, message: str) -> None:
        super().__init__(message)
        self.port = port


def listen(port: int) -> list[socket.socket]:
    """Listen on localhost only, for both IPv4 and IPv6: "localhost" can mean either."""
    try:
        sockets = [socket.create_server(("127.0.0.1", port))]
        port = sockets[0].getsockname()[1]
        try:
            sockets.append(socket.create_server(("::1", port), family=socket.AF_INET6))
        except OSError as error:
            if error.errno == errno.EADDRINUSE:
                sockets[0].close()
                raise
            logger.info("IPv6 isn't available, so only IPv4 is used")
    except OSError as error:
        if error.errno == errno.EADDRINUSE:
            message = f"Another program is using port {port}."
        else:
            message = f"Port {port} can't be used: {error.strerror}."
        raise PortTaken(port, message) from error
    return sockets


def why_not(port: int) -> str | None:
    """Why this port can't be used, in words meant for the streamer, or None if it can."""
    if not LOWEST <= port <= HIGHEST:
        return f"Choose a port from {LOWEST} to {HIGHEST}."
    if port == MIX_IT_UP:
        return f"Mix It Up uses port {port} itself. Choose another one."
    if port in BLOCKED:
        return f"Browsers and OBS don't open port {port}. Choose another one."
    try:
        sockets = listen(port)
    except PortTaken as error:
        return f"{error} Choose another one."
    for listening in sockets:
        listening.close()
    return None


def next_free(port: int) -> int:
    """The first port after this one that can be used."""
    for other in chain(range(port + 1, HIGHEST + 1), range(LOWEST, port)):
        if why_not(other) is None:
            return other
    raise PortTaken(port, "No port can be used.")
