"""应用配置。"""

from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True, slots=True)
class Settings:
    """后端运行配置。"""

    app_name: str = "Smart Warehouse Multi-Robot Scheduling and Digital Twin System"
    version: str = "1.0.0"
    database_url: str = f"sqlite:///{(BASE_DIR / 'data' / 'warehouse.db').as_posix()}"
    base_tick_seconds: float = 0.5


settings = Settings()
