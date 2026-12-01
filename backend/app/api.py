"""REST API 路由。"""

from fastapi import APIRouter, HTTPException

from app import __version__
from app.schemas import OrderCreate, SpeedUpdate
from app.simulation.engine import SimulationEngine


def create_api_router(engine: SimulationEngine) -> APIRouter:
    """创建绑定指定仿真引擎的 API 路由。"""

    router = APIRouter(prefix="/api")

    @router.get("/health")
    async def health() -> dict[str, object]:
        return {"status": "ok", "service": "warehouse-twin-backend", "version": __version__}

    @router.get("/map")
    async def get_map() -> dict[str, object]:
        return engine.warehouse_map.to_dict()

    @router.get("/state")
    async def get_state() -> dict[str, object]:
        return engine.snapshot()

    @router.get("/orders")
    async def get_orders() -> list[dict[str, object]]:
        return list(engine.snapshot()["orders"])

    @router.post("/orders", status_code=201)
    async def create_order(request: OrderCreate) -> dict[str, object]:
        try:
            return await engine.create_order(
                request.pickup_code,
                request.dropoff_code,
                request.priority,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    async def call_control(action: str) -> dict[str, object]:
        try:
            method = getattr(engine, action)
            return await method()
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.post("/simulation/start")
    async def start_simulation() -> dict[str, object]:
        return await call_control("start")

    @router.post("/simulation/pause")
    async def pause_simulation() -> dict[str, object]:
        return await call_control("pause")

    @router.post("/simulation/resume")
    async def resume_simulation() -> dict[str, object]:
        return await call_control("resume")

    @router.post("/simulation/stop")
    async def stop_simulation() -> dict[str, object]:
        return await call_control("stop")

    @router.post("/simulation/step")
    async def step_simulation() -> dict[str, object]:
        return await call_control("step")

    @router.post("/simulation/reset")
    async def reset_simulation() -> dict[str, object]:
        return await engine.reset()

    @router.put("/simulation/speed")
    async def update_speed(request: SpeedUpdate) -> dict[str, object]:
        try:
            return await engine.set_speed(request.speed)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @router.post("/simulation/save", status_code=201)
    async def save_simulation() -> dict[str, object]:
        return await engine.save_run()

    @router.get("/runs")
    async def get_runs() -> list[dict[str, object]]:
        return engine.recent_runs()

    return router
