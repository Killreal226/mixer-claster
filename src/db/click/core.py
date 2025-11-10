import clickhouse_connect
from clickhouse_connect.driver.asyncclient import AsyncClient
from pandas import DataFrame

from src.config import DBConfig


class ClickhouseManager:
    def __init__(self, client: AsyncClient):
        self.client = client

    @classmethod
    async def connect(
        cls, conf: DBConfig, database: str
    ) -> 'ClickhouseManager':
        client = await clickhouse_connect.get_async_client(
            host=conf.host,
            port=conf.port,
            username=conf.username,
            password=conf.password,
            database=database
        )
        return cls(client)

    async def select(
        self,
        query: str,
        params: dict | None = None,
        column_formats: dict[str, str] | None = None,
        as_df: bool = True
    ) -> DataFrame:
        if as_df:
            response = await self.client.query_df(
                query, parameters=params, column_formats=column_formats
            )
        else:
            response = await self.client.query(
                query, parameters=params, column_formats=column_formats
            )
            response = response.result_rows
        return response

    async def disconnect(self):
        await self.client.close()
