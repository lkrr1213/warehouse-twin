"""测试夹具：全部使用临时 SQLite 数据库。"""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from app.database import Database
from app.domain.entities import Order
from app.domain.enums import OrderStatus
from app.main import create_app
from app.models import OrderModel
from app.simulation.engine import SimulationEngine


@pytest.fixture
def database(tmp_path) -> Database:
    db = Database(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    db.create_tables()
    yield db
    db.dispose()


@pytest.fixture
def engine(database: Database) -> SimulationEngine:
    return SimulationEngine(database.session_factory, base_tick_seconds=60.0)


@pytest.fixture
def add_order(database: Database, engine: SimulationEngine) -> Callable[..., Order]:
    def factory(*, pickup, dropoff, priority: int = 3, created_tick: int = 0) -> Order:
        with database.session_factory() as session:
            record = OrderModel(
                pickup_x=pickup.x,
                pickup_y=pickup.y,
                dropoff_x=dropoff.x,
                dropoff_y=dropoff.y,
                priority=priority,
                status=OrderStatus.WAITING.value,
                created_tick=created_tick,
            )
            session.add(record)
            session.commit()
        order = Order(
            id=record.id,
            pickup=pickup,
            dropoff=dropoff,
            priority=priority,
            created_tick=created_tick,
        )
        engine.orders.append(order)
        return order

    return factory


@pytest.fixture
def client(tmp_path) -> TestClient:
    app = create_app(
        database_url=f"sqlite:///{(tmp_path / 'api.db').as_posix()}",
        base_tick_seconds=60.0,
    )
    with TestClient(app) as test_client:
        yield test_client
