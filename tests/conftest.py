import asyncio
import os
import secrets
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

test_directory = TemporaryDirectory()
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{Path(test_directory.name) / 'test.sqlite3'}"
os.environ["SECRET_KEY"] = secrets.token_urlsafe(32)


@pytest.fixture(scope="session", autouse=True)
def demo_database():
    from app.database import engine
    from app.seed import seed_database

    asyncio.run(seed_database("admin123"))
    yield
    asyncio.run(engine.dispose())
    test_directory.cleanup()
