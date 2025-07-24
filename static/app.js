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

