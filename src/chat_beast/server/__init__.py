"""The local web server: event intake and overlay, and the runner that drives the beast."""

from chat_beast.server.runner import Output
from chat_beast.server.web import create_app

__all__ = ["Output", "create_app"]
