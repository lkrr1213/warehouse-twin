"""SQLAlchemy 持久化模型。"""

from datetime import UTC, datetime

from sqlalchemy import DateTime, Float, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utc_now() -> datetime:
    """返回带时区的当前 UTC 时间。"""

    return datetime.now(UTC)


class Base(DeclarativeBase):
    """ORM 模型基类。"""


class OrderModel(Base):
    """订单数据库记录。"""

    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pickup_x: Mapped[int] = mapped_column(Integer, nullable=False)
    pickup_y: Mapped[int] = mapped_column(Integer, nullable=False)
    dropoff_x: Mapped[int] = mapped_column(Integer, nullable=False)
    dropoff_y: Mapped[int] = mapped_column(Integer, nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    assigned_robot_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_tick: Mapped[int] = mapped_column(Integer, nullable=False)
    assigned_tick: Mapped[int | None] = mapped_column(Integer, nullable=True)
    completed_tick: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )


class SimulationRunModel(Base):
    """手动保存的仿真实验汇总。"""

    __tablename__ = "simulation_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    total_ticks: Mapped[int] = mapped_column(Integer, nullable=False)
    total_orders: Mapped[int] = mapped_column(Integer, nullable=False)
    completed_orders: Mapped[int] = mapped_column(Integer, nullable=False)
    average_completion_ticks: Mapped[float] = mapped_column(Float, nullable=False)
    total_distance: Mapped[int] = mapped_column(Integer, nullable=False)
    utilization: Mapped[float] = mapped_column(Float, nullable=False)
    conflict_count: Mapped[int] = mapped_column(Integer, nullable=False)
