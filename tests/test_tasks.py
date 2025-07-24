"""Automated tests for task-sprout-api using FastAPI TestClient."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from main import TaskStore, create_app


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    """Create a FastAPI TestClient backed by an isolated temporary JSON file."""
    store = TaskStore(tmp_path / "tasks.json")
    app = create_app(store=store)
    return TestClient(app)


def test_serves_ui_and_docs(client: TestClient):
    home = client.get("/")
    assert home.status_code == 200
    assert "Task Sprout" in home.text

    docs = client.get("/docs")
    assert docs.status_code == 200


def test_initial_seed_tasks_and_stats(client: TestClient):
    resp = client.get("/api/tasks")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["tasks"]) >= 3

    stats = client.get("/api/tasks/stats")
    assert stats.status_code == 200
    s = stats.json()
    assert s["total"] == len(data["tasks"])
    assert s["todo"] + s["doing"] + s["done"] == s["total"]


def test_create_update_filter_and_delete_task(client: TestClient):
    # Validation error for empty title
    bad = client.post("/api/tasks", json={"title": "   ", "priority": "high"})
    assert bad.status_code == 422

    # Create a new task
    created = client.post(
        "/api/tasks",
        json={
            "title": "Learn FastAPI routers",
            "description": "Read the docs and build an endpoint",
            "priority": "high",
            "status": "todo",
        },
    )
    assert created.status_code == 201
    task = created.json()
    task_id = task["id"]
    assert task["title"] == "Learn FastAPI routers"
    assert task["priority"] == "high"
    assert task["status"] == "todo"

    # Update status to done via PATCH
    patched = client.patch(f"/api/tasks/{task_id}", json={"status": "done"})
    assert patched.status_code == 200
    assert patched.json()["status"] == "done"

    # Filter by status=done and priority=high
    filtered = client.get("/api/tasks?status=done&priority=high")
    assert filtered.status_code == 200
    assert any(t["id"] == task_id for t in filtered.json()["tasks"])

    # Delete task
    deleted = client.delete(f"/api/tasks/{task_id}")
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True

    # Missing task returns 404
    missing = client.patch(f"/api/tasks/{task_id}", json={"status": "todo"})
    assert missing.status_code == 404
