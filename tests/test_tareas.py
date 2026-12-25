def test_login_screen_shows_the_initial_admin_name(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "Marta" in response.text
