from sqlalchemy.ext.asyncio import create_async_engine, AsyncConnection
from sqlalchemy import text, Table, MetaData
from sqlalchemy.dialects.postgresql import insert as pg_insert
import pandas as pd

from src.config import DBConfig


class PostgresManager:
    def __init__(self, conn: AsyncConnection):
        self.conn = conn

    @classmethod
    async def connect(cls, conf: DBConfig, database: str) -> 'PostgresManager':
        url = (
            f"postgresql+asyncpg://{conf.username}:{conf.password}"
            f"@{conf.host}:{conf.port}/{database}"
        )
        engine = create_async_engine(url, echo=False)
        conn = await engine.connect()
        return cls(conn)

    async def select(
        self, query: str, params: dict | None = None
    ) -> list[dict]:
        result = await self.conn.execute(text(query), params or {})
        return result.mappings().all()

    async def insert_many(
        self,
        table_name: str,
        data: list[dict] | pd.DataFrame,
        on_conflict: list[str] | None = None
    ) -> None:
        if isinstance(data, pd.DataFrame):
            data = data.to_dict(orient="records")

        def do_insert(sync_conn):
            metadata = MetaData()
            table = Table(table_name, metadata, autoload_with=sync_conn)
            stmt = pg_insert(table).values(data)
            if on_conflict:
                stmt = stmt.on_conflict_do_nothing(index_elements=on_conflict)
            sync_conn.execute(stmt)

        await self.conn.run_sync(do_insert)
        await self.conn.commit()

    async def execute(self, query: str, params: dict | None = None):
        await self.conn.execute(text(query), params or {})
        await self.conn.commit()

    async def disconnect(self):
        await self.conn.close()
