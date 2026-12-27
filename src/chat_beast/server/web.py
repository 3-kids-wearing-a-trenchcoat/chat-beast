"""The web app: `/event` for bots, `/beast` for OBS."""

import asyncio
import dataclasses
import logging
from collections.abc import AsyncIterator, Callable, Collection, Mapping
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from chat_beast.server.access import LocalOnly
from chat_beast.server.intake import InvalidEvent, parse_event
from chat_beast.server.runner import Runner, Scene

OVERLAY = Path(__file__).parents[1] / "overlay"

# Images may come from other people, and SVG files can contain scripts.
IMAGE_HEADERS = {
    "Cache-Control": "no-cache",
    "Content-Security-Policy": "sandbox; default-src 'none'; style-src 'unsafe-inline'",
    "X-Content-Type-Options": "nosniff",
}

logger = logging.getLogger(__name__)


type Receive = Callable[[Mapping[str, str]], Mapping[str, str]]
"""An adapter's chance to translate the query of an arriving event."""


def create_app(
    images_folder: Path,
    runner: Runner,
    receive: Receive = dict,
    more_images: Callable[[], Collection[str]] = tuple,
) -> FastAPI:
    """The web app for one beast. The runner runs for as long as the app does. `more_images` gives
    the names of images in the folder that the beast itself doesn't use."""
    known_extras: set[str] = set()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        running = asyncio.create_task(runner.run())
        yield
        running.cancel()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(LocalOnly)
    app.mount("/overlay", StaticFiles(directory=OVERLAY))

    @app.get("/event")
    async def event(request: Request) -> JSONResponse:
        try:
            event = parse_event(receive(request.query_params))
        except InvalidEvent as error:
            logger.warning("Rejected an event: %s", error)
            received = " ".join(f"{name}={value}" for name, value in request.query_params.items())
            runner.history.reject(received[:200], str(error), datetime.now())
            return _reply(400, "rejected", str(error))
        for field in event.extras.keys() - known_extras:
            logger.info("Events have an extra field, %r. Is it a typo?", field[:100])
            if len(known_extras) < 100:
                known_extras.add(field)
        if not runner.submit(event):
            logger.warning("Rejected an event: too many are waiting")
            return _reply(503, "rejected", "too many events are waiting")
        return _reply(202, "accepted")

    @app.get("/beast")
    async def beast() -> FileResponse:
        return FileResponse(OVERLAY / "beast.html", headers={"Cache-Control": "no-cache"})

    @app.get("/images/{name}")
    async def image(name: str) -> FileResponse:
        if name not in runner.image_names and name not in more_images():
            raise HTTPException(404)
        return FileResponse(images_folder / name, headers=IMAGE_HEADERS)

    @app.websocket("/beast/state")
    async def state(socket: WebSocket) -> None:
        await socket.accept()

        async def send_pictures() -> None:
            async for scene in runner.picture.follow():
                try:
                    await socket.send_json(_state(scene))
                except WebSocketDisconnect:
                    return

        sending = asyncio.create_task(send_pictures())
        try:
            async for _ in socket.iter_text():
                pass  # The overlay sends nothing; this ends when it disconnects.
        finally:
            sending.cancel()

    return app


def _state(scene: Scene) -> dict[str, object]:
    """A scene as the overlay gets it."""
    return {
        "images": [f"/images/{quote(image)}" for image in scene.images],
        "placement": scene.placement.model_dump(),
        "meters": [
            {
                "trait": meter.trait,
                "placement": meter.placement.model_dump(),
                "bars": None
                if meter.bars is None
                else [dataclasses.asdict(bar) for bar in meter.bars],
            }
            for meter in scene.meters
        ],
    }


def _reply(code: int, status: str, reason: str | None = None) -> JSONResponse:
    content = {"status": status} if reason is None else {"status": status, "reason": reason}
    return JSONResponse(content, code, headers={"Cache-Control": "no-store"})
