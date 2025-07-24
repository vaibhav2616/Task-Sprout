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


