from fastapi.testclient import TestClient

from web_app import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_add():
    assert client.get("/add/2/3").json() == {"sum": 5}


def test_add_rejects_text():
    assert client.get("/add/two/3").status_code == 422