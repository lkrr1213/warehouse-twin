"""WebSocket 连接与安全广播管理。"""

import asyncio
import logging

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WebSocketManager:
    """维护 WebSocket 客户端连接。"""

    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket) -> None:
        """接受并登记一个 WebSocket 客户端。"""

        await websocket.accept()
        async with self._lock:
            self._connections.add(websocket)

    async def disconnect(self, websocket: WebSocket) -> None:
        """移除已断开的客户端。"""

        async with self._lock:
            self._connections.discard(websocket)

    async def send_state(self, websocket: WebSocket, snapshot: dict[str, object]) -> None:
        """向单个客户端发送状态快照。"""

        await websocket.send_json({"type": "simulation_state", "data": snapshot})

    async def broadcast(self, snapshot: dict[str, object]) -> None:
        """向所有已连接客户端广播状态快照。"""

        async with self._lock:
            connections = tuple(self._connections)
        disconnected: list[WebSocket] = []
        for websocket in connections:
            try:
                await self.send_state(websocket, snapshot)
            # 具体异常类型取决于所使用的 ASGI 服务器。
            except Exception as exc:
                logger.debug("WebSocket broadcast failed: %s", exc)
                disconnected.append(websocket)
        if disconnected:
            async with self._lock:
                for websocket in disconnected:
                    self._connections.discard(websocket)
