import os

import psycopg
import pytest
from fastapi.testclient import TestClient

TEST_DB = "family_dock_test"

# Antes de importar la app: los tests nunca usan la base ni los datos de desarrollo
with psycopg.connect(autocommit=True) as conn:
    if not conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", [TEST_DB]).fetchone():
        conn.execute(f"CREATE DATABASE {TEST_DB}")

os.environ.update(
    PGDATABASE=TEST_DB,
    ADMIN_NAME="Marta",
    ADMIN_PIN="4821",
    SESSION_SECRET="secreto-solo-para-tests-no-usar-fuera",
)

from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def empty_database():
    with psycopg.connect(dbname=TEST_DB, autocommit=True) as conn:
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")


@pytest.fixture
def client():
    # El "with" ejecuta el arranque de la app
    with TestClient(app) as client:
        yield client
