import re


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
