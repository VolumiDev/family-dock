import psycopg
from fastapi import FastAPI

app = FastAPI(title="Family Dock")


@app.get("/health")
def health():
    # La conexión se configura con las variables PG* del entorno
    with psycopg.connect(connect_timeout=3) as conn:
        conn.execute("SELECT 1")
    return {"status": "ok"}
