import re

from fastapi.testclient import TestClient

from app.main import app


def log_in(client, name, pin):
    # Toca su card y escribe el PIN, como haría la persona
    cards = re.findall(r'<a [^>]*href="(/login/\d+)">(.*?)</a>', client.get("/").text, re.DOTALL)
    link = next((href for href, card in cards if f">{name}<" in card), None)
    assert link, f"No hay card para {name}"
    page = client.get(link).text
    user_id = re.search(r'name="user_id" value="(\d+)"', page).group(1)
    return client.post("/login", data={"user_id": user_id, "pin": pin})


def test_login_screen_shows_the_initial_admin_name(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "Marta" in response.text


def test_correct_pin_shows_my_tasks(client):
    response = log_in(client, "Marta", "4821")

    assert response.status_code == 200
    assert "Mis tareas" in response.text


def test_my_tasks_without_login_takes_me_to_the_login_screen(client):
    response = client.get("/tasks")

    assert response.url.path == "/"
    assert "Mis tareas" not in response.text


def test_wrong_pin_shows_a_warning_keeps_me_out_and_lets_me_retry(client):
    response = log_in(client, "Marta", "1111")

    assert "PIN incorrecto" in response.text
    assert client.get("/tasks").url.path == "/"
    assert "Mis tareas" in log_in(client, "Marta", "4821").text


def test_a_noted_task_appears_in_my_pending_list(client):
    log_in(client, "Marta", "4821")

    response = client.post("/tasks", data={"text": "Sacar la basura"})

    assert response.url.path == "/tasks"
    assert "<li>Sacar la basura</li>" in response.text


def test_logout_keeps_me_out_and_the_task_is_there_when_i_return(client):
    log_in(client, "Marta", "4821")
    client.post("/tasks", data={"text": "Sacar la basura"})

    response = client.post("/logout")

    assert response.url.path == "/"
    assert client.get("/tasks").url.path == "/"
    assert "<li>Sacar la basura</li>" in log_in(client, "Marta", "4821").text


def test_a_task_without_text_is_not_noted(client):
    log_in(client, "Marta", "4821")

    for text in ["", "   "]:
        response = client.post("/tasks", data={"text": text})

        assert response.status_code == 200
        assert response.url.path == "/tasks"
        assert "<li>" not in response.text


def test_restarting_with_another_name_and_pin_keeps_the_existing_user(client, monkeypatch):
    monkeypatch.setenv("ADMIN_NAME", "Lucas")
    monkeypatch.setenv("ADMIN_PIN", "9999")

    with TestClient(app) as restarted:
        assert "Lucas" not in restarted.get("/").text
        assert "PIN incorrecto" in log_in(restarted, "Marta", "9999").text
        assert "Mis tareas" in log_in(restarted, "Marta", "4821").text
