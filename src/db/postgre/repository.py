import pandas as pd

from src.db.postgre.core import PostgresManager
from src.db.postgre import queries


class Repository:
    def __init__(self, db_manager: PostgresManager):
        self._manager = db_manager

    async def insert_many(
        self,
        table_name: str,
        data: list[dict] | pd.DataFrame,
        on_conflict: list[str] | None = None
    ) -> None:
        await self._manager.insert_many(table_name, data, on_conflict)

    async def get_existing_addresses(self, addresses: list[str]) -> list[str]:
        data = await self._manager.select(
            queries.GET_EXISTING_ADDRESSES,
            {'addresses': addresses}
        )
        return [row['address'] for row in data]

    async def get_existing_hashes(self, hashes: list[str]) -> list[str]:
        data = await self._manager.select(
            queries.GET_EXISTING_HASHES,
            {'hashes': hashes}
        )
        return [row['hash'] for row in data]


def get_repo(db_manager: PostgresManager) -> Repository:
    return Repository(db_manager)
