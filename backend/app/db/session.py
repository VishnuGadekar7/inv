from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from .models import Base

BACKEND = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND.parent / ".env", extra="ignore")
    database_url: str = "sqlite:///inventory.db"


url = make_url(Settings().database_url)
if url.drivername != "sqlite" or not url.database or url.database == ":memory:" or url.query:
    raise ValueError("Expected a file-based sqlite:/// URL without query parameters")
DATABASE_PATH = (BACKEND / url.database).resolve()
engine = create_engine(url.set(database=str(DATABASE_PATH)))


@event.listens_for(engine, "connect")
def configure_sqlite(connection, _):
    connection.isolation_level = None
    connection.execute("PRAGMA foreign_keys = ON")


@event.listens_for(engine, "begin")
def begin_transaction(connection):
    connection.exec_driver_sql("BEGIN")


Session = sessionmaker(engine)


def initialize():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)
