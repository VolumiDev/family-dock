import hashlib
import hmac
import os
import re
from contextlib import asynccontextmanager
from pathlib import Path

import psycopg
from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

templates = Jinja2Templates(directory=Path(__file__).parent / "templates")

# Quien conozca el secreto puede fabricar la cookie de cualquier usuario sin saber su PIN.
# El mínimo de longitud descarta también el valor de ejemplo de .env.example.
SESSION_SECRET = os.environ["SESSION_SECRET"]
if len(SESSION_SECRET) < 32:
    raise RuntimeError(
        "SESSION_SECRET debe tener al menos 32 caracteres. Genera uno con: openssl rand -hex 32"
    )


def hash_pin(pin, salt=None):
    salt = salt or os.urandom(16)
    return salt + hashlib.scrypt(pin.encode(), salt=salt, n=2**14, r=8, p=1)


def initial_admin_pin():
    # El teclado de la pantalla de entrada solo permite 4 cifras
    pin = os.environ["ADMIN_PIN"]
    if not re.fullmatch(r"[0-9]{4}", pin):
        raise RuntimeError("ADMIN_PIN debe tener exactamente 4 cifras")
    return pin


def pin_matches(pin, pin_hash):
    # Los primeros 16 bytes guardados son la sal
    return hmac.compare_digest(hash_pin(pin, pin_hash[:16]), pin_hash)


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
        conn.execute(
            """CREATE TABLE IF NOT EXISTS tasks (
                id serial PRIMARY KEY,
                user_id integer NOT NULL REFERENCES users (id),
                text text NOT NULL
            )"""
        )
        if not conn.execute("SELECT 1 FROM users").fetchone():
            conn.execute(
                "INSERT INTO users (name, role, pin_hash) VALUES (%s, 'admin', %s)",
                [os.environ["ADMIN_NAME"], hash_pin(initial_admin_pin())],
            )
    yield


app = FastAPI(title="Family Dock", lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET)


@app.get("/")
def login_screen(request: Request):
    with psycopg.connect() as conn:
        users = conn.execute("SELECT id, name FROM users ORDER BY name").fetchall()
    return templates.TemplateResponse(request, "login.html", {"users": users})


@app.get("/login/{user_id}")
def pin_screen(request: Request, user_id: int):
    with psycopg.connect() as conn:
        user = conn.execute("SELECT id, name FROM users WHERE id = %s", [user_id]).fetchone()
    if not user:
        return RedirectResponse("/")
    return templates.TemplateResponse(request, "pin.html", {"user_id": user[0], "name": user[1]})


@app.post("/login")
def log_in(request: Request, user_id: int = Form(), pin: str = Form()):
    with psycopg.connect() as conn:
        user = conn.execute("SELECT name, pin_hash FROM users WHERE id = %s", [user_id]).fetchone()
    if not user:
        return RedirectResponse("/", status_code=303)
    name, pin_hash = user
    if not pin_matches(pin, pin_hash):
        context = {"user_id": user_id, "name": name, "error": "PIN incorrecto"}
        return templates.TemplateResponse(request, "pin.html", context)
    request.session["user_id"] = user_id
    return RedirectResponse("/tasks", status_code=303)


@app.post("/logout")
def log_out(request: Request):
    request.session.clear()
    return RedirectResponse("/", status_code=303)


@app.get("/tasks")
def my_tasks(request: Request):
    if "user_id" not in request.session:
        return RedirectResponse("/")
    with psycopg.connect() as conn:
        tasks = conn.execute(
            "SELECT text FROM tasks WHERE user_id = %s ORDER BY id", [request.session["user_id"]]
        ).fetchall()
    return templates.TemplateResponse(request, "tasks.html", {"tasks": tasks})


@app.post("/tasks")
def add_task(request: Request, text: str = Form("")):
    if "user_id" not in request.session:
        return RedirectResponse("/", status_code=303)
    text = text.strip()
    if text:
        with psycopg.connect() as conn:
            conn.execute(
                "INSERT INTO tasks (user_id, text) VALUES (%s, %s)",
                [request.session["user_id"], text],
            )
    return RedirectResponse("/tasks", status_code=303)


@app.get("/health")
def health():
    # La conexión se configura con las variables PG* del entorno
    with psycopg.connect(connect_timeout=3) as conn:
        conn.execute("SELECT 1")
    return {"status": "ok"}
