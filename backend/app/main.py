"""FastAPI 应用入口。"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.api import create_api_router
from app.config import settings
from app.database import Database
from app.simulation.engine import SimulationEngine
from app.websocket_manager import WebSocketManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


def create_app(
    database_url: str | None = None,
    base_tick_seconds: float | None = None,
) -> FastAPI:
    """创建 FastAPI 应用。"""

    database = Database(database_url or settings.database_url)
    websocket_manager = WebSocketManager()
    engine = SimulationEngine(
        database.session_factory,
        broadcast=websocket_manager.broadcast,
        base_tick_seconds=(
            settings.base_tick_seconds
            if base_tick_seconds is None
            else base_tick_seconds
        ),
    )

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        database.create_tables()
        yield
        await engine.shutdown()
        database.dispose()

    application = FastAPI(
        title=settings.app_name,
        version=settings.version,
        lifespan=lifespan,
    )
    application.state.database = database
    application.state.simulation_engine = engine
    application.state.websocket_manager = websocket_manager
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.include_router(create_api_router(engine))

    @application.websocket("/ws/simulation")
    async def simulation_websocket(websocket: WebSocket) -> None:
        await websocket_manager.connect(websocket)
        try:
            await websocket_manager.send_state(websocket, engine.snapshot())
            while True:
                await websocket.receive()
        except WebSocketDisconnect:
            await websocket_manager.disconnect(websocket)
        except Exception:
            await websocket_manager.disconnect(websocket)

    return application


app = create_app()
