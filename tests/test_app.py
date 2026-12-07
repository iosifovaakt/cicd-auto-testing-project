import pytest
import app as app_module


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_db = tmp_path / "test_tasks.db"

    monkeypatch.setattr(
        app_module,
        "DB_PATH",
        test_db
    )

    app_module.init_db()

    flask_app = app_module.create_app({
        "TESTING": True
    })

    with flask_app.test_client() as client:
        yield client


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200

    data = response.get_json()

    assert data["status"] == "ok"
    assert data["service"] == "task-manager"


def test_home_page(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"CI/CD Testing System" in response.data
    assert b"Task Management" in response.data


def test_add_task_positive(client):
    response = client.post(
        "/tasks",
        data={
            "title": "Run automated tests",
            "priority": "High"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Run automated tests" in response.data
    assert b"High" in response.data


def test_add_task_negative_empty_title(client):
    response = client.post(
        "/tasks",
        data={
            "title": "",
            "priority": "Medium"
        }
    )

    assert response.status_code == 400

    data = response.get_json()

    assert data["error"] == "Task title is required"


def test_toggle_task(client):
    client.post(
        "/tasks",
        data={
            "title": "Toggle test task",
            "priority": "Medium"
        }
    )

    response = client.post(
        "/tasks/1/toggle",
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Completed" in response.data


def test_unknown_task_toggle_returns_404(client):
    response = client.post("/tasks/999/toggle")

    assert response.status_code == 404

    data = response.get_json()

    assert data["error"] == "Task not found"


def test_delete_task(client):
    client.post(
        "/tasks",
        data={
            "title": "Delete this task",
            "priority": "Low"
        }
    )

    response = client.post(
        "/tasks/1/delete",
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Delete this task" not in response.data


def test_priority_is_saved(client):
    response = client.post(
        "/tasks",
        data={
            "title": "Critical CI task",
            "priority": "High"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Critical CI task" in response.data
    assert b"High" in response.data


def test_search_filter(client):
    client.post(
        "/tasks",
        data={
            "title": "Build Docker image",
            "priority": "High"
        }
    )

    client.post(
        "/tasks",
        data={
            "title": "Prepare documentation",
            "priority": "Low"
        }
    )

    response = client.get("/?q=Docker")

    assert response.status_code == 200
    assert b"Build Docker image" in response.data
    assert b"Prepare documentation" not in response.data


def test_metrics_endpoint(client):
    client.get("/health")

    response = client.get("/metrics")

    assert response.status_code == 200

    assert b"flask_http_requests_total" in response.data
    assert b"flask_http_request_duration_seconds" in response.data
