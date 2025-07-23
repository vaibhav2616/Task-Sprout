"""FastAPI backend and JSON task store for Task Sprout API."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DEFAULT_DATA_FILE = BASE_DIR / "data" / "tasks.json"

Priority = Literal["low", "medium", "high"]
TaskStatus = Literal["todo", "doing", "done"]

SEED_TASKS: list[dict[str, Any]] = [
    {
        "id": 1,
        "title": "Explore FastAPI interactive docs",
        "description": "Click 'Open API Docs (/docs)' in the top right to test endpoints interactively.",
        "priority": "high",
        "status": "todo",
        "created_at": "2026-01-01T09:00:00Z",
        "updated_at": "2026-01-01T09:00:00Z",
    },
    {
        "id": 2,
        "title": "Read Pydantic validation schemas",
        "description": "Check TaskCreate and TaskUpdate in main.py to see how invalid payloads return 422.",
        "priority": "medium",
        "status": "doing",
        "created_at": "2026-01-02T09:00:00Z",
        "updated_at": "2026-01-02T09:00:00Z",
    },
    {
        "id": 3,
        "title": "Understand PATCH vs POST",
        "description": "Move this task from To Do -> Doing -> Done and inspect the PATCH request.",
        "priority": "low",
        "status": "done",
        "created_at": "2026-01-03T09:00:00Z",
        "updated_at": "2026-01-03T09:00:00Z",
    },
]


class TaskCreate(BaseModel):
    """Schema for creating a new task."""

    title: str = Field(..., max_length=120)
    description: str = Field(default="", max_length=400)
    priority: Priority = "medium"
    status: TaskStatus = "todo"

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Task title cannot be empty.")
        return cleaned

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str) -> str:
        return value.strip()


class TaskUpdate(BaseModel):
    """Schema for partially updating an existing task."""

    title: str | None = Field(default=None, max_length=120)
    description: str | None = Field(default=None, max_length=400)
    priority: Priority | None = None
    status: TaskStatus | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Task title cannot be empty.")
        return cleaned

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None


class TaskOut(BaseModel):
    """Response model for a single task."""

    id: int
    title: str
    description: str
    priority: Priority
    status: TaskStatus
    created_at: str
    updated_at: str


class TaskStore:
    """Thread-safe JSON persistence layer for tasks."""

    def __init__(self, data_file: Path = DEFAULT_DATA_FILE) -> None:
        self.data_file = Path(data_file)
        self._lock = threading.Lock()
        self._ensure_initialized()

    def _ensure_initialized(self) -> None:
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.data_file.exists():
            self._write_all(list(SEED_TASKS))

    def _read_all(self) -> list[dict[str, Any]]:
        with self.data_file.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, list) else []

    def _write_all(self, tasks: list[dict[str, Any]]) -> None:
        with self.data_file.open("w", encoding="utf-8") as fh:
            json.dump(tasks, fh, indent=2, ensure_ascii=False)

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def list_tasks(
        self,
        task_status: TaskStatus | None = None,
        priority: Priority | None = None,
        search: str | None = None,
    ) -> list[dict[str, Any]]:
        with self._lock:
            tasks = self._read_all()

        if task_status:
            tasks = [t for t in tasks if t["status"] == task_status]
        if priority:
            tasks = [t for t in tasks if t["priority"] == priority]
        if search:
            term = search.strip().lower()
            tasks = [
                t
                for t in tasks
                if term in t["title"].lower() or term in t["description"].lower()
            ]
        return list(reversed(tasks))

    def get_stats(self) -> dict[str, Any]:
        with self._lock:
            tasks = self._read_all()
        total = len(tasks)
        todo = sum(1 for t in tasks if t["status"] == "todo")
        doing = sum(1 for t in tasks if t["status"] == "doing")
        done = sum(1 for t in tasks if t["status"] == "done")
        completion_percent = round((done / total) * 100) if total else 0
        return {
            "total": total,
            "todo": todo,
            "doing": doing,
            "done": done,
            "completion_percent": completion_percent,
        }

    def create_task(self, payload: TaskCreate) -> dict[str, Any]:
        with self._lock:
            tasks = self._read_all()
            next_id = max((t["id"] for t in tasks), default=0) + 1
            now = self._now_iso()
            task = {
                "id": next_id,
                "title": payload.title,
                "description": payload.description,
                "priority": payload.priority,
                "status": payload.status,
                "created_at": now,
                "updated_at": now,
            }
            tasks.append(task)
            self._write_all(tasks)
            return task

    def update_task(self, task_id: int, payload: TaskUpdate) -> dict[str, Any] | None:
        changes = payload.model_dump(exclude_unset=True)
        with self._lock:
            tasks = self._read_all()
            for task in tasks:
                if task["id"] == task_id:
                    for key, val in changes.items():
                        if val is not None:
                            task[key] = val
                    task["updated_at"] = self._now_iso()
                    self._write_all(tasks)
                    return task
        return None

    def delete_task(self, task_id: int) -> bool:
        with self._lock:
            tasks = self._read_all()
            remaining = [t for t in tasks if t["id"] != task_id]
            if len(remaining) == len(tasks):
                return False
            self._write_all(remaining)
            return True


def create_app(store: TaskStore | None = None) -> FastAPI:
    """Build and configure the FastAPI application."""
    active_store = store or TaskStore()

    app = FastAPI(
        title="Task Sprout API",
        description="Beginner Foundation Level 2: FastAPI + Pydantic + JSON persistence.",
        version="1.0.0",
    )

    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/", include_in_schema=False)
    def serve_home() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/tasks")
    def list_tasks(
        task_status: TaskStatus | None = Query(default=None, alias="status"),
        priority: Priority | None = Query(default=None),
        search: str | None = Query(default=None),
    ) -> dict[str, Any]:
        tasks = active_store.list_tasks(
            task_status=task_status, priority=priority, search=search
        )
        return {"tasks": tasks, "count": len(tasks)}

    @app.get("/api/tasks/stats")
    def task_stats() -> dict[str, Any]:
        return active_store.get_stats()

    @app.post("/api/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
    def create_task(payload: TaskCreate) -> dict[str, Any]:
        return active_store.create_task(payload)

    @app.patch("/api/tasks/{task_id}", response_model=TaskOut)
    def update_task(task_id: int, payload: TaskUpdate) -> dict[str, Any]:
        updated = active_store.update_task(task_id, payload)
        if updated is None:
            raise HTTPException(status_code=404, detail="Task not found")
        return updated

    @app.delete("/api/tasks/{task_id}")
    def delete_task(task_id: int) -> dict[str, Any]:
        if not active_store.delete_task(task_id):
            raise HTTPException(status_code=404, detail="Task not found")
        return {"deleted": True, "id": task_id}

    return app


app = create_app()
