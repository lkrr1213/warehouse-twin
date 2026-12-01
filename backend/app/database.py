"""SQLite 数据库初始化与会话管理。"""

from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session, sessionmaker

from .models import Base


class Database:
    """封装 SQLAlchemy 引擎与会话工厂。"""

    def __init__(self, database_url: str) -> None:
        url = make_url(database_url)
        if url.drivername.startswith("sqlite") and url.database not in (None, ":memory:"):
            Path(url.database).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        self.engine: Engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False}
            if url.drivername.startswith("sqlite")
            else {},
        )
        self.session_factory = sessionmaker(
            bind=self.engine,
            class_=Session,
            expire_on_commit=False,
        )

    def create_tables(self) -> None:
        """创建所有缺失的数据表。"""

        Base.metadata.create_all(self.engine)

    def dispose(self) -> None:
        """释放数据库连接池。"""

        self.engine.dispose()
