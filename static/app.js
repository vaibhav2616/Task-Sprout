const filters = {
  status: "",
  priority: "",
  search: "",
};

const el = {
  statTotal: document.getElementById("stat-total"),
  statTodo: document.getElementById("stat-todo"),
  statDoing: document.getElementById("stat-doing"),
  statDone: document.getElementById("stat-done"),
  statPercent: document.getElementById("stat-percent"),
  progressFill: document.getElementById("progress-fill"),
  taskForm: document.getElementById("task-form"),
  taskTitle: document.getElementById("task-title"),
  taskDesc: document.getElementById("task-desc"),
  taskPriority: document.getElementById("task-priority"),
  taskStatus: document.getElementById("task-status"),
  formMessage: document.getElementById("form-message"),
  statusTabs: document.getElementById("status-tabs"),
  filterPriority: document.getElementById("filter-priority"),
  filterSearch: document.getElementById("filter-search"),
  tasksContainer: document.getElementById("tasks-container"),
};

async function apiJson(url, options = {}) {
  const res = await fetch(url, options);
  const data = await res.json();
  if (!res.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map((d) => d.msg).join(", ")
      : data.detail || "Something went wrong";
    throw new Error(detail);
  }
  return data;
}

async function loadStats() {
  const s = await apiJson("/api/tasks/stats");
  el.statTotal.textContent = String(s.total);
  el.statTodo.textContent = String(s.todo);
  el.statDoing.textContent = String(s.doing);
  el.statDone.textContent = String(s.done);
  el.statPercent.textContent = `${s.completion_percent}%`;
  el.progressFill.style.width = `${s.completion_percent}%`;
}

function renderTasks(tasks) {
  el.tasksContainer.innerHTML = "";
  if (tasks.length === 0) {
    const empty = document.createElement("p");
    empty.className = "hint";
    empty.textContent = "No tasks match your current filters.";
    el.tasksContainer.appendChild(empty);
    return;
  }

  for (const task of tasks) {
    const card = document.createElement("article");
    card.className = `task-card${task.status === "done" ? " is-done" : ""}`;

    const main = document.createElement("div");
    main.className = "task-main";

    const titleRow = document.createElement("div");
    titleRow.className = "task-title-row";

    const title = document.createElement("span");
    title.className = "task-title";
    title.textContent = task.title;

    const prio = document.createElement("span");
    prio.className = `prio-badge prio-${task.priority}`;
    prio.textContent = task.priority;

    titleRow.append(title, prio);
    main.appendChild(titleRow);

    if (task.description) {
      const desc = document.createElement("p");
      desc.className = "task-desc";
      desc.textContent = task.description;
      main.appendChild(desc);
    }

    const controls = document.createElement("div");
    controls.className = "task-controls";

    const statusSelect = document.createElement("select");
    statusSelect.setAttribute("aria-label", `Status for ${task.title}`);
    for (const [value, label] of [
      ["todo", "To Do"],
      ["doing", "Doing"],
      ["done", "Done"],
    ]) {
      const opt = document.createElement("option");
      opt.value = value;
      opt.textContent = label;
      opt.selected = task.status === value;
      statusSelect.appendChild(opt);
    }
    statusSelect.addEventListener("change", async () => {
      await apiJson(`/api/tasks/${task.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: statusSelect.value }),
      });
      await refreshAll();
    });

    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "btn btn-danger";
    delBtn.textContent = "Delete";
    delBtn.addEventListener("click", async () => {
      await apiJson(`/api/tasks/${task.id}`, { method: "DELETE" });
      await refreshAll();
    });

    controls.append(statusSelect, delBtn);
    card.append(main, controls);
    el.tasksContainer.appendChild(card);
  }
}

async function loadTasks() {
  const params = new URLSearchParams();
  if (filters.status) params.set("status", filters.status);
  if (filters.priority) params.set("priority", filters.priority);
  if (filters.search.trim()) params.set("search", filters.search.trim());
  const qs = params.toString() ? `?${params.toString()}` : "";
  const data = await apiJson(`/api/tasks${qs}`);
  renderTasks(data.tasks);
}

async function refreshAll() {
  await Promise.all([loadStats(), loadTasks()]);
}

el.taskForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  el.formMessage.textContent = "";
  el.formMessage.className = "feedback";

  try {
    await apiJson("/api/tasks", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: el.taskTitle.value,
        description: el.taskDesc.value,
        priority: el.taskPriority.value,
        status: el.taskStatus.value,
      }),
    });
    el.taskForm.reset();
    el.taskPriority.value = "medium";
    el.taskStatus.value = "todo";
    el.formMessage.textContent = "Task created!";
    el.formMessage.classList.add("ok");
    await refreshAll();
  } catch (err) {
    el.formMessage.textContent = err.message;
    el.formMessage.classList.add("error");
  }
});

el.statusTabs.addEventListener("click", (event) => {
  const btn = event.target.closest("button[data-status]");
  if (!btn) return;
  filters.status = btn.dataset.status || "";
  for (const tab of el.statusTabs.querySelectorAll(".tab")) {
    tab.classList.toggle("active", tab === btn);
  }
  loadTasks();
});

el.filterPriority.addEventListener("change", () => {
  filters.priority = el.filterPriority.value;
  loadTasks();
});

el.filterSearch.addEventListener("input", () => {
  filters.search = el.filterSearch.value;
  loadTasks();
});

refreshAll();
