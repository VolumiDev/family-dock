import hashlib
import os
from contextlib import asynccontextmanager
from pathlib import Path

import psycopg
from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates

templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


def hash_pin(pin):
    salt = os.urandom(16)
    return salt + hashlib.scrypt(pin.encode(), salt=salt, n=2**14, r=8, p=1)


@asynccontextmanager
async def lifespan(app):
    with psycopg.connect() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS users (
                id serial PRIMARY KEY,
                name text NOT NULL,
                role text NOT NULL,
                pin_hash bytea NOT NULL
            )"""
        )
        if not conn.execute("SELECT 1 FROM users").fetchone():
            conn.execute(
                "INSERT INTO users (name, role, pin_hash) VALUES (%s, 'admin', %s)",
                [os.environ["ADMIN_NAME"], hash_pin(os.environ["ADMIN_PIN"])],
            )
    yield


app = FastAPI(title="Family Dock", lifespan=lifespan)


@app.get("/")
def login_screen(request: Request):
    with psycopg.connect() as conn:
        users = conn.execute("SELECT id, name FROM users ORDER BY name").fetchall()
    return templates.TemplateResponse(request, "login.html", {"users": users})


@app.get("/health")
def health():
    # La conexión se configura con las variables PG* del entorno
    with psycopg.connect(connect_timeout=3) as conn:
        conn.execute("SELECT 1")
    return {"status": "ok"}
