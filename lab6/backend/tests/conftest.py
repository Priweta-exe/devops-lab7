import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

# Never use the application's regular database for pytest.
os.environ.update(
    DB_ADDR=os.getenv("TEST_DB_HOST", "127.0.0.1"),
    DB_PORT=os.getenv("TEST_DB_PORT", "5432"),
    DB_NAME="lab7_test",
    DB_USER="lab7",
    DB_PASSWORD="lab7_test",
)

from user_backend.__main__ import app
from user_backend.db import session
from user_backend.db.initdb import initdb


@pytest.fixture(scope="session")
def schema():
    initdb()
    yield
    session.engine.dispose()


@pytest.fixture
def client(schema, monkeypatch):
    # Each request commits its savepoint. Roll back the outer transaction
    # after the test, including when an assertion fails.
    with session.engine.connect() as conn:
        transaction = conn.begin()
        try:
            maker = sessionmaker(bind=conn, join_transaction_mode="create_savepoint")
            monkeypatch.setattr(session, "_session", maker)
            with TestClient(app) as test_client:
                yield test_client
        finally:
            transaction.rollback()
