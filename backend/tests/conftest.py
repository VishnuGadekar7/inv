import os
import tempfile
from pathlib import Path

import pytest

# Set before importing any app module. Refuse to reset any other database.
folder = tempfile.TemporaryDirectory()
path = Path(folder.name, "qa.db")
os.environ["DATABASE_URL"] = "sqlite:///" + path.as_posix()
os.environ.update(LLM_BASE_URL="http://127.0.0.1:1", LLM_API_KEY="unused", LLM_MODEL="test")

from app.db.models import Base
from app.db.seed import seed
from app.db.session import engine, DATABASE_PATH


@pytest.fixture(autouse=True)
def isolated():
    if DATABASE_PATH != path or engine.url.database != str(path):
        pytest.fail("Unexpected database")
    Base.metadata.drop_all(engine)
    seed()
    yield
    engine.dispose()


def pytest_sessionfinish(session, exitstatus):
    engine.dispose()
    folder.cleanup()
