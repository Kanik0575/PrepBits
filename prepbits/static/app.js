const state = { problems: [], dashboard: null };

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

function md(text) {
  return String(text || "")
    .replace(/\\n/g, "\n")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/^### (.*)$/gm, "<h3>$1</h3>")
    .replace(/^- (.*)$/gm, "<li>$1</li>")
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
}

function setLoading(id, text = "Thinking...") {
  document.getElementById(id).innerHTML = `<span class="muted">${text}</span>`;
}

function renderDashboard() {
  const d = state.dashboard;
  document.getElementById("metrics").innerHTML = [
    ["Problems", d.total],
    ["Solved", d.solved],
    ["Due now", d.due],
    ["Mastery", `${d.mastery}%`],
  ].map(([label, value]) => `<div class="metric"><span>${label}</span><strong>${value}</strong></div>`).join("");

  document.getElementById("topics").innerHTML = d.topics.map((t) => {
    const pct = Math.round((t.solved / t.total) * 100);
    return `<div class="topic-row">
      <div class="topic-top"><strong>${t.topic}</strong><span>${t.solved}/${t.total}</span></div>
      <div class="bar"><span style="width:${pct}%"></span></div>
    </div>`;
  }).join("");

  document.getElementById("weak-list").innerHTML = d.weak.map((p) => `
    <div class="weak-row">
      <div class="problem-top"><strong>${p.title}</strong><span class="pill">${p.topic}</span></div>
      <span class="muted">${p.difficulty} · quality ${p.last_quality ?? "new"} · attempts ${p.attempts}</span>
    </div>
  `).join("");
}

function populateSelects() {
  const options = ['<option value="">General / no problem</option>'].concat(
    state.problems.map((p) => `<option value="${p.id}">${p.title} · ${p.topic}</option>`)
  ).join("");
  ["tutor-problem", "review-problem", "attempt-problem"].forEach((id) => {
    document.getElementById(id).innerHTML = options;
  });
  const topics = [...new Set(state.problems.map((p) => p.topic))].sort();
  document.getElementById("quiz-topic").innerHTML = topics.map((topic) => `<option>${topic}</option>`).join("");
}

function renderProblemTable() {
  document.getElementById("problem-table").innerHTML = state.problems.map((p) => `
    <div class="problem-row">
      <div class="problem-top"><strong>${p.title}</strong><span class="pill">${p.difficulty}</span></div>
      <span class="muted">${p.topic} · ${p.pattern || "pattern TBD"} · status ${p.status}</span>
    </div>
  `).join("");
}

async function refresh() {
  const health = await api("/api/health");
  document.getElementById("provider-status").textContent = `provider: ${health.provider.active}`;
  state.problems = await api("/api/problems");
  state.dashboard = await api("/api/dashboard");
  renderDashboard();
  populateSelects();
  renderProblemTable();
}

document.querySelectorAll(".nav").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".nav").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".view").forEach((view) => view.classList.remove("active"));
    button.classList.add("active");
    document.getElementById(button.dataset.view).classList.add("active");
    document.getElementById("view-title").textContent = button.textContent;
  });
});

async function buildPlan() {
  setLoading("plan-output", "Planner agent is selecting problems...");
  const payload = {
    minutes: Number(document.getElementById("plan-minutes").value),
    intensity: document.getElementById("plan-intensity").value,
  };
  const data = await api("/api/plan", { method: "POST", body: JSON.stringify(payload) });
  document.getElementById("plan-provider").textContent = data.provider;
  const picks = data.picks.map((p) => `${p.slot} (${p.minutes}m): ${p.problem.title} [${p.problem.topic}]`).join("\n");
  document.getElementById("plan-output").innerHTML = md(`${picks}\n\n${data.coach_note}`);
}

document.getElementById("start-plan").addEventListener("click", () => {
  document.querySelector('[data-view="planner"]').click();
  buildPlan();
});
document.getElementById("plan-button").addEventListener("click", buildPlan);

document.getElementById("tutor-button").addEventListener("click", async () => {
  setLoading("tutor-output");
  const problemId = document.getElementById("tutor-problem").value;
  const data = await api("/api/tutor", {
    method: "POST",
    body: JSON.stringify({
      problem_id: problemId ? Number(problemId) : null,
      question: document.getElementById("tutor-question").value,
    }),
  });
  document.getElementById("tutor-provider").textContent = data.provider;
  document.getElementById("tutor-output").innerHTML = md(data.answer);
});

document.getElementById("review-button").addEventListener("click", async () => {
  setLoading("review-output", "Reviewer agent is reading your code...");
  const problemId = document.getElementById("review-problem").value;
  const data = await api("/api/review", {
    method: "POST",
    body: JSON.stringify({
      problem_id: problemId ? Number(problemId) : null,
      language: document.getElementById("review-language").value,
      code: document.getElementById("review-code").value,
    }),
  });
  document.getElementById("review-provider").textContent = data.provider;
  document.getElementById("review-output").innerHTML = md(data.review);
});

document.getElementById("quiz-button").addEventListener("click", async () => {
  setLoading("quiz-output", "Quizzer agent is preparing a drill...");
  const data = await api("/api/quiz", {
    method: "POST",
    body: JSON.stringify({
      topic: document.getElementById("quiz-topic").value,
      level: document.getElementById("quiz-level").value,
    }),
  });
  document.getElementById("quiz-provider").textContent = data.provider;
  document.getElementById("quiz-output").innerHTML = md(data.quiz);
});

document.getElementById("attempt-button").addEventListener("click", async () => {
  const problemId = document.getElementById("attempt-problem").value;
  if (!problemId) return;
  const data = await api(`/api/problems/${problemId}/attempt`, {
    method: "POST",
    body: JSON.stringify({
      quality: Number(document.getElementById("attempt-quality").value),
      notes: document.getElementById("attempt-notes").value,
    }),
  });
  document.getElementById("attempt-output").textContent = `Saved. Next due: ${new Date(data.due_at).toLocaleString()}`;
  await refresh();
});

refresh().catch((err) => {
  document.body.innerHTML = `<pre style="padding:24px;color:#a94442">${err.stack || err}</pre>`;
});
