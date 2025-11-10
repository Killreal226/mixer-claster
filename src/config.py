from loguru import logger
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import BaseModel


DATETIME_PATTERN = "%Y-%m-%d %H:%M:%S"


class BaseConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file="./config/conf.env", extra="ignore", env_nested_delimiter="__"
    )


class DBConfig(BaseModel):
    host: str
    port: int
    username: str
    password: str


class Config(BaseConfig):
    click: DBConfig
    postgre: DBConfig
    tx_root: str


logger.add('./config/logs.log', rotation="1024 MB", level="INFO")
