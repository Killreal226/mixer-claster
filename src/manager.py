from src.db.postgre.repository import Repository as PostgresRepository
from src.db.click.repository import Repository as ClickRepository
from src.db.click.core import ClickhouseManager
from src.config import Config
from src.db.postgre.core import PostgresManager
from src.db.click.repository import get_repo as get_click_repo
from src.db.postgre.repository import get_repo as get_postgres_repo


class Manager:
    postgres_repo: PostgresRepository
    click_repo: ClickRepository

    _postgres_manager: PostgresManager
    _click_manager: ClickhouseManager

    @classmethod
    async def create(cls, conf: Config) -> 'Manager':
        self = cls()

        self._click_manager = await ClickhouseManager.connect(
            conf.click, 'btc'
        )
        self.click_repo = get_click_repo(self._click_manager)

        self._postgres_manager = await PostgresManager.connect(
            conf.postgre, 'mixed_wallets'
        )
        self.postgres_repo = get_postgres_repo(self._postgres_manager)

        return self

    async def close(self) -> None:
        await self._click_manager.disconnect()
        await self._postgres_manager.disconnect()
