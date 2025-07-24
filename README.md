# Task Sprout API

**Level 2 — Beginner Foundation**

A clean FastAPI task manager demonstrating REST CRUD operations, Pydantic input validation, automatic OpenAPI docs (`/docs`), and a beginner-friendly web UI.

![Task Sprout Preview](preview.png)

## What You Will Learn

- Defining FastAPI routes (`@app.get`, `@app.post`, `@app.patch`, `@app.delete`)
- Validating request bodies automatically using Pydantic `BaseModel` and `Literal` types
- Returning proper HTTP status codes (`201 Created`, `404 Not Found`, `422 Unprocessable Entity`)
- Computing derived statistics (`/api/tasks/stats`)
- Serving static HTML/CSS/JS alongside API routes with FastAPI `StaticFiles`

## How to Run

```bash
pip install -r requirements.txt
python app.py
```

- Web UI: **http://127.0.0.1:8000**
- Interactive Swagger Docs: **http://127.0.0.1:8000/docs**

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/tasks` | List tasks (optional `?status=`, `?priority=`, `?search=`) |
| `GET` | `/api/tasks/stats` | Return total/todo/doing/done counts & completion % |
| `POST` | `/api/tasks` | Create a new task |
| `PATCH` | `/api/tasks/{task_id}` | Partially update a task's title, description, priority, or status |
| `DELETE` | `/api/tasks/{task_id}` | Delete a task |

## Running Tests

```bash
python -m pytest
```

## Next Challenges to Try

1. Add a `due_date` field to `TaskCreate` and `TaskUpdate`.
2. Add an "Edit Title" inline modal in the UI calling `PATCH /api/tasks/{id}`.
3. Add a `DELETE /api/tasks?status=done` endpoint to clear completed tasks.
