import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.mark.parametrize("pin", ["", "123", "12345", "abcd", " 1234", "١٢٣٤"])
def test_no_crea_un_admin_con_un_pin_que_no_se_puede_teclear(monkeypatch, pin):
    monkeypatch.setenv("ADMIN_PIN", pin)

    with pytest.raises(RuntimeError, match="ADMIN_PIN debe tener exactamente 4 cifras"):
        with TestClient(app):
            pass

    # Al corregirlo, el siguiente arranque crea el admin con el PIN bueno
    monkeypatch.setenv("ADMIN_PIN", "4821")
    with TestClient(app) as client:
        response = client.post("/login", data={"user_id": 1, "pin": "4821"}, follow_redirects=False)
    assert response.headers["location"] == "/tasks"


def test_con_el_admin_ya_creado_no_se_mira_el_pin(monkeypatch, client):
    monkeypatch.setenv("ADMIN_PIN", "abcd")

    with TestClient(app) as restarted:
        assert restarted.get("/health").status_code == 200
