import pytest
import app as app_module

@pytest.fixture()
def client(tmp_path, monkeypatch):
    test_db = tmp_path / "test_tasks.db"
    monkeypatch.setattr(app_module, "DB_PATH", test_db)
    app_module.init_db()
    flask_app = app_module.create_app({"TESTING": True})
    return flask_app.test_client()

def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"

def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"CI/CD Automated Testing Demo" in response.data

def test_add_task_positive(client):
    response = client.post("/tasks", data={"title": "Run pytest"}, follow_redirects=True)
    assert response.status_code == 200
    assert b"Run pytest" in response.data

def test_add_task_negative_empty_title(client):
    response = client.post("/tasks", data={"title": ""})
    assert response.status_code == 400

def test_unknown_task_toggle_returns_404(client):
    response = client.post("/tasks/999/toggle")
    assert response.status_code == 404
