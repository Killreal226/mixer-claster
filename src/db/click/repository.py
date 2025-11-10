from pandas import DataFrame

from src.db.click.core import ClickhouseManager
from src.db.click import queries


class Repository:
    def __init__(self, db_manager: ClickhouseManager):
        self._manager = db_manager

    async def get_tx_counterparties(self, hash: str) -> DataFrame:
        return await self._manager.select(
            queries.GET_TX_COUNTERPARTIES,
            {'hash': hash}
        )

    async def get_txs(self, addresses: list[str]) -> DataFrame:
        return await self._manager.select(
            queries.GET_TXS,
            {'addresses': addresses}
        )


def get_repo(db_manager: ClickhouseManager) -> Repository:
    return Repository(db_manager)
