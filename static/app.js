const ROLE_DEFS = [
  { id: "researcher", label: "1. Researcher AI", defaultModel: "sim-research-pro" },
  { id: "coder", label: "2. Coder AI", defaultModel: "sim-coder-sonnet" },
  { id: "qa", label: "3. QA Engineer AI", defaultModel: "sim-qa-sentinel" },
  { id: "reviewer", label: "4. Project Reviewer AI", defaultModel: "sim-reviewer-opus" },
];

const state = {
  providers: [],
  presets: [],
  roleConfigs: {},
  activeRunId: null,
  activeRun: null,
  selectedFilePath: null,
  eventSource: null,
};

const els = {
  serverBadge: document.getElementById("serverBadge"),
  exportMdBtn: document.getElementById("exportMdBtn"),
  exportZipBtn: document.getElementById("exportZipBtn"),
  presetContainer: document.getElementById("presetContainer"),
  goalInput: document.getElementById("goalInput"),
  constraintsInput: document.getElementById("constraintsInput"),
  autoFixToggle: document.getElementById("autoFixToggle"),
  launchBtn: document.getElementById("launchBtn"),
  cancelBtn: document.getElementById("cancelBtn"),
  formError: document.getElementById("formError"),
  roleCards: document.getElementById("roleCards"),
  historyList: document.getElementById("historyList"),
  refreshHistoryBtn: document.getElementById("refreshHistoryBtn"),
  feedContainer: document.getElementById("feedContainer"),
  fileList: document.getElementById("fileList"),
  activeFileName: document.getElementById("activeFileName"),
  codeContent: document.getElementById("codeContent"),
  copyCodeBtn: document.getElementById("copyCodeBtn"),
  fileCountBadge: document.getElementById("fileCountBadge"),
  qaBadge: document.getElementById("qaBadge"),
  reviewScoreBadge: document.getElementById("reviewScoreBadge"),
  qaDashboard: document.getElementById("qaDashboard"),
  reviewDashboard: document.getElementById("reviewDashboard"),
  appPreviewFrame: document.getElementById("appPreviewFrame"),
  previewEmptyState: document.getElementById("previewEmptyState"),
  previewUrlText: document.getElementById("previewUrlText"),
  refreshPreviewBtn: document.getElementById("refreshPreviewBtn"),
  openNewTabBtn: document.getElementById("openNewTabBtn"),
  previewBadge: document.getElementById("previewBadge"),
};

function escapeHtml(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function renderInlineMarkdown(text) {
  let out = escapeHtml(text);
  out = out.replace(/`([^`]+)`/g, "<code>$1</code>");
  out = out.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  out = out.replace(/\*([^*]+)\*/g, "<em>$1</em>");
  return out;
}

function renderMarkdown(md) {
  if (!md) return "";
  const lines = md.replace(/\r\n/g, "\n").split("\n");
  const html = [];
  let inCode = false;
  let codeLines = [];
  let inList = false;
  let inTable = false;
  let tableHeaderDone = false;

  const closeList = () => {
    if (inList) {
      html.push("</ul>");
      inList = false;
    }
  };
  const closeTable = () => {
    if (inTable) {
      html.push("</tbody></table>");
      inTable = false;
      tableHeaderDone = false;
    }
  };

  for (const line of lines) {
    if (line.trim().startsWith("```")) {
      closeList();
      closeTable();
      if (!inCode) {
        inCode = true;
        codeLines = [];
      } else {
        html.push(`<pre><code>${escapeHtml(codeLines.join("\n"))}</code></pre>`);
        inCode = false;
      }
      continue;
    }

    if (inCode) {
      codeLines.push(line);
      continue;
    }

    const trimmed = line.trim();
    if (!trimmed) {
      closeList();
      closeTable();
      continue;
    }

    if (trimmed.startsWith("|") && trimmed.endsWith("|")) {
      closeList();
      const cells = trimmed.slice(1, -1).split("|").map((c) => c.trim());
      if (cells.every((c) => /^[-:]+$/.test(c))) {
        tableHeaderDone = true;
        continue;
      }
      if (!inTable) {
        inTable = true;
        tableHeaderDone = false;
        html.push('<table class="md-table"><thead><tr>');
        for (const cell of cells) html.push(`<th>${renderInlineMarkdown(cell)}</th>`);
        html.push("</tr></thead><tbody>");
      } else {
        html.push("<tr>");
        for (const cell of cells) html.push(`<td>${renderInlineMarkdown(cell)}</td>`);
        html.push("</tr>");
      }
      continue;
    }
    closeTable();

    if (trimmed.startsWith("### ")) {
      closeList();
      html.push(`<h3>${renderInlineMarkdown(trimmed.slice(4))}</h3>`);
    } else if (trimmed.startsWith("## ")) {
      closeList();
      html.push(`<h2>${renderInlineMarkdown(trimmed.slice(3))}</h2>`);
    } else if (trimmed.startsWith("# ")) {
      closeList();
      html.push(`<h1>${renderInlineMarkdown(trimmed.slice(2))}</h1>`);
    } else if (/^[-*]\s+/.test(trimmed) || /^\d+\.\s+/.test(trimmed)) {
      if (!inList) {
        html.push("<ul>");
        inList = true;
      }
      const itemText = trimmed.replace(/^[-*]\s+|^\d+\.\s+/, "");
      html.push(`<li>${renderInlineMarkdown(itemText)}</li>`);
    } else {
      closeList();
      html.push(`<p>${renderInlineMarkdown(trimmed)}</p>`);
    }
  }

  if (inCode) html.push(`<pre><code>${escapeHtml(codeLines.join("\n"))}</code></pre>`);
  closeList();
  closeTable();
  return html.join("\n");
}

function getStoredKey(provider) {
  return sessionStorage.getItem(`synapse_key_${provider}`) || "";
}

function setStoredKey(provider, value) {
  if (value) {
    sessionStorage.setItem(`synapse_key_${provider}`, value);
  } else {
    sessionStorage.removeItem(`synapse_key_${provider}`);
  }
}

function initRoleDefaults() {
  for (const role of ROLE_DEFS) {
    state.roleConfigs[role.id] = {
      provider: "simulated",
      model: role.defaultModel,
      api_key: "",
      base_url: "",
      temperature: 0.3,
    };
  }
}

function renderRoleCards() {
  els.roleCards.innerHTML = "";
  for (const role of ROLE_DEFS) {
    const cfg = state.roleConfigs[role.id];
    const card = document.createElement("div");
    card.className = "role-card";

    const providerOptions = state.providers
      .map((p) => `<option value="${escapeHtml(p.id)}" ${p.id === cfg.provider ? "selected" : ""}>${escapeHtml(p.name)}</option>`)
      .join("");

    const activeProv = state.providers.find((p) => p.id === cfg.provider) || state.providers[0];
    const modelOptions = (activeProv?.models || [])
      .map((m) => `<option value="${escapeHtml(m.id)}" ${m.id === cfg.model ? "selected" : ""}>${escapeHtml(m.label)}</option>`)
      .join("");

    card.innerHTML = `
      <div class="role-card-header" role="button" tabindex="0" aria-expanded="false">
        <span class="role-card-title">
          <span class="role-dot"></span>
          ${escapeHtml(role.label)}
        </span>
        <span class="role-card-summary">${escapeHtml(cfg.model)}</span>
      </div>
      <div class="role-card-body" hidden>
        <label class="field-label">AI Provider</label>
        <select data-role="${role.id}" data-field="provider">${providerOptions}</select>

        <label class="field-label">Model Preset</label>
        <select data-role="${role.id}" data-field="modelPreset">${modelOptions}</select>

        <label class="field-label">Model ID</label>
        <input type="text" data-role="${role.id}" data-field="model" value="${escapeHtml(cfg.model)}" />

        <div class="api-fields" ${cfg.provider === "simulated" ? "hidden" : ""}>
          <label class="field-label">API Key (session-only, never saved to disk)</label>
          <input type="password" data-role="${role.id}" data-field="api_key" placeholder="Enter API key" value="${escapeHtml(cfg.api_key || getStoredKey(cfg.provider))}" />
          <label class="field-label">Base URL (optional)</label>
          <input type="text" data-role="${role.id}" data-field="base_url" placeholder="${escapeHtml(activeProv?.default_base_url || "")}" value="${escapeHtml(cfg.base_url)}" />
        </div>
      </div>
    `;

    const header = card.querySelector(".role-card-header");
    const body = card.querySelector(".role-card-body");
    const toggle = () => {
      const open = body.hasAttribute("hidden");
      if (open) body.removeAttribute("hidden");
      else body.setAttribute("hidden", "");
      header.setAttribute("aria-expanded", String(open));
    };
    header.addEventListener("click", toggle);
    header.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        toggle();
      }
    });

    card.querySelectorAll("select, input").forEach((input) => {
      input.addEventListener("change", (e) => handleRoleFieldChange(e.target));
      if (input.tagName === "INPUT") {
        input.addEventListener("input", (e) => handleRoleFieldChange(e.target));
      }
    });

    els.roleCards.appendChild(card);
  }
  syncPipelineMeta();
}

function handleRoleFieldChange(target) {
  const roleId = target.dataset.role;
  const field = target.dataset.field;
  const cfg = state.roleConfigs[roleId];
  if (!cfg) return;

  if (field === "provider") {
    cfg.provider = target.value;
    const prov = state.providers.find((p) => p.id === cfg.provider);
    if (prov && prov.models.length > 0) {
      cfg.model = prov.models[0].id;
    }
    cfg.api_key = getStoredKey(cfg.provider);
    cfg.base_url = "";
    renderRoleCards();
    return;
  }

  if (field === "modelPreset") {
    cfg.model = target.value;
    renderRoleCards();
    return;
  }

  if (field === "api_key") {
    cfg.api_key = target.value;
    setStoredKey(cfg.provider, target.value);
    return;
  }

  cfg[field] = target.value;
  syncPipelineMeta();
}

function syncPipelineMeta() {
  for (const role of ROLE_DEFS) {
    const metaEl = document.getElementById(`meta-${role.id}`);
    if (metaEl) metaEl.textContent = state.roleConfigs[role.id].model;
  }
}

function updatePipelineBar(run) {
  for (const role of ROLE_DEFS) {
    const node = document.querySelector(`.stage-node[data-role="${role.id}"]`);
    const statusEl = document.getElementById(`status-${role.id}`);
    const stage = run?.stages?.[role.id];
    const status = stage?.status || "idle";
    node.classList.remove("is-running", "is-done", "is-failed");
    if (status === "running") node.classList.add("is-running");
    else if (status === "done") node.classList.add("is-done");
    else if (status === "failed" || status === "cancelled") node.classList.add("is-failed");

    const dur = stage?.duration_ms ? ` (${(stage.duration_ms / 1000).toFixed(1)}s)` : "";
    statusEl.textContent = `${status}${dur}`;
  }
}

function renderPresets() {
  els.presetContainer.innerHTML = "";
  for (const preset of state.presets) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "preset-chip";
    btn.textContent = preset.title;
    btn.addEventListener("click", () => {
      els.goalInput.value = preset.prompt;
      els.constraintsInput.value = preset.constraints;
    });
    els.presetContainer.appendChild(btn);
  }
}

function renderFeed(run) {
  if (!run || !run.timeline?.length) {
    els.feedContainer.innerHTML = `
      <div class="empty-state">
        <h3>Ready for Multi-Model Collaboration</h3>
        <p>Type your request (e.g. <em>"Build an e-commerce application"</em>) and click <strong>Launch Multi-AI Team</strong>.</p>
      </div>`;
    return;
  }

  els.feedContainer.innerHTML = "";
  for (const item of run.timeline) {
    const roleInfo = ROLE_DEFS.find((r) => r.id === item.role) || { label: item.role };
    const card = document.createElement("article");
    card.className = "agent-card";
    card.id = `card-${item.id}`;
    const cycleLabel = item.cycle > 1 ? ` · Fix Cycle ${item.cycle}` : "";
    const durLabel = item.duration_ms ? ` · ${(item.duration_ms / 1000).toFixed(2)}s` : "";

    card.innerHTML = `
      <header class="agent-card-header">
        <div class="agent-badge">
          <span class="role-dot"></span>
          <span>${escapeHtml(roleInfo.label)}${escapeHtml(cycleLabel)}</span>
        </div>
        <div class="agent-meta">${escapeHtml(item.provider)}:${escapeHtml(item.model)} · ${escapeHtml(item.status)}${escapeHtml(durLabel)}</div>
      </header>
      <div class="agent-body">${renderMarkdown(item.output || "_Thinking..._")}</div>
    `;
    els.feedContainer.appendChild(card);

    if (item.role === "researcher" && item.status === "done") {
      els.feedContainer.appendChild(createHandoffEl("Research Brief handed off → Coder AI"));
    }
    if (item.role === "qa" && item.status === "done" && run.timeline.some((t) => t.role === "coder" && t.cycle > item.cycle)) {
      els.feedContainer.appendChild(createHandoffEl(`QA found issues in Cycle ${item.cycle} ↺ Triggered Coder Auto-Fix`));
    }
  }

  if (run.error) {
    const errDiv = document.createElement("div");
    errDiv.className = "error-banner";
    errDiv.textContent = `Pipeline stopped: ${run.error}`;
    els.feedContainer.appendChild(errDiv);
  }
}

function createHandoffEl(text) {
  const div = document.createElement("div");
  div.className = "handoff-banner";
  div.textContent = text;
  return div;
}

function renderPreview(run, forceReload = false) {
  const hasFiles = run?.files && run.files.length > 0;
  if (!run || !hasFiles) {
    els.previewEmptyState.hidden = false;
    els.appPreviewFrame.hidden = true;
    els.previewUrlText.textContent = `${window.location.origin}/preview/`;
    els.openNewTabBtn.disabled = true;
    els.refreshPreviewBtn.disabled = true;
    return;
  }

  els.previewEmptyState.hidden = true;
  els.appPreviewFrame.hidden = false;
  els.openNewTabBtn.disabled = false;
  els.refreshPreviewBtn.disabled = false;

  const previewUrl = `/preview/${run.id}`;
  els.previewUrlText.textContent = `${window.location.origin}${previewUrl}`;

  if (forceReload || els.appPreviewFrame.dataset.loadedRun !== run.id) {
    els.appPreviewFrame.dataset.loadedRun = run.id;
    els.appPreviewFrame.src = `${previewUrl}?t=${Date.now()}`;
  }
}

function renderCodeExplorer(run) {
  const files = run?.files || [];
  const staticChecks = run?.qa?.static_checks || [];
  els.fileCountBadge.textContent = String(files.length);

  if (!files.length) {
    els.fileList.innerHTML = '<li class="history-empty">No code generated yet.</li>';
    els.activeFileName.textContent = "Select a file";
    els.codeContent.textContent = "// Generated project files will appear here.";
    els.copyCodeBtn.disabled = true;
    return;
  }

  if (!state.selectedFilePath || !files.some((f) => f.path === state.selectedFilePath)) {
    state.selectedFilePath = files[0].path;
  }

  els.fileList.innerHTML = "";
  for (const file of files) {
    const check = staticChecks.find((c) => c.file === file.path);
    const li = document.createElement("li");
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `file-btn ${file.path === state.selectedFilePath ? "active" : ""}`;
    const badge = check ? `<span class="pill ${check.status === "PASS" ? "pill-ok" : "pill-fail"}">${check.status}</span>` : "";
    btn.innerHTML = `<span>${escapeHtml(file.path)}</span>${badge}`;
    btn.addEventListener("click", () => {
      state.selectedFilePath = file.path;
      renderCodeExplorer(state.activeRun);
    });
    li.appendChild(btn);
    els.fileList.appendChild(li);
  }

  const active = files.find((f) => f.path === state.selectedFilePath) || files[0];
  els.activeFileName.textContent = `${active.path} (${active.language})`;
  els.codeContent.textContent = active.content;
  els.copyCodeBtn.disabled = false;
}

function renderQaDashboard(run) {
  const qa = run?.qa;
  if (!qa) {
    els.qaBadge.textContent = "—";
    els.qaDashboard.innerHTML = `
      <div class="empty-state">
        <h3>QA Verification Pending</h3>
        <p>Once the Coder finishes, the QA Engineer AI audits functionality, interactive states, and syntax.</p>
      </div>`;
    return;
  }

  els.qaBadge.textContent = qa.verdict;
  const verdictClass = qa.verdict === "PASS" ? "pill-ok" : "pill-warn";
  const rows = (qa.tests || [])
    .map((t) => {
      const stClass = t.status === "PASS" ? "pill-ok" : t.status === "WARN" ? "pill-warn" : "pill-fail";
      return `<tr>
        <td class="mono">${escapeHtml(t.id)}</td>
        <td>${escapeHtml(t.category)}</td>
        <td>${escapeHtml(t.assertion)}</td>
        <td><span class="pill ${stClass}">${escapeHtml(t.status)}</span></td>
      </tr>`;
    })
    .join("");

  const staticItems = (qa.static_checks || [])
    .map((c) => `<li><span class="mono">${escapeHtml(c.file)}</span>: <strong>${escapeHtml(c.status)}</strong> — ${escapeHtml(c.detail)}</li>`)
    .join("");

  els.qaDashboard.innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">QA Verdict</div>
        <div class="kpi-value"><span class="pill ${verdictClass}">${escapeHtml(qa.verdict)}</span></div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Estimated Coverage</div>
        <div class="kpi-value">${escapeHtml(qa.coverage)}%</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">QA Cycle</div>
        <div class="kpi-value">Cycle ${escapeHtml(qa.cycle || 1)}</div>
      </div>
    </div>

    <div class="panel">
      <div class="panel-header"><h2>Automated Syntax &amp; DOM Verification</h2></div>
      <ul>${staticItems || '<li class="history-empty">All generated files passed structural checks.</li>'}</ul>
    </div>

    <div class="panel">
      <div class="panel-header"><h2>QA Verification Matrix</h2></div>
      <table class="md-table">
        <thead><tr><th>ID</th><th>Category</th><th>Assertion</th><th>Status</th></tr></thead>
        <tbody>${rows || '<tr><td colspan="4">No structured test rows parsed.</td></tr>'}</tbody>
      </table>
    </div>
  `;
}

function renderReviewDashboard(run) {
  const review = run?.review;
  const reviewTimeline = (run?.timeline || []).find((t) => t.role === "reviewer");
  if (!review) {
    els.reviewScoreBadge.textContent = "—";
    els.reviewDashboard.innerHTML = `
      <div class="empty-state">
        <h3>Whole-Project Review Pending</h3>
        <p>After QA completes, the Project Reviewer AI scores architecture, code quality, security, and release readiness.</p>
      </div>`;
    return;
  }

  els.reviewScoreBadge.textContent = `${review.overall_score}/100`;
  const approved = review.release_verdict.toUpperCase().includes("APPROVED");
  const bars = (review.categories || [])
    .map(
      (cat) => `
      <div class="score-bar-row">
        <div class="score-bar-top">
          <span>${escapeHtml(cat.name)}</span>
          <span>${escapeHtml(cat.score)}/100</span>
        </div>
        <div class="progress-track"><div class="progress-fill" style="width:${Math.min(100, Math.max(0, cat.score))}%"></div></div>
        <div class="score-summary">${renderInlineMarkdown(cat.summary)}</div>
      </div>`
    )
    .join("");

  els.reviewDashboard.innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">Overall Project Score</div>
        <div class="kpi-value">${escapeHtml(review.overall_score)} / 100</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Release Sign-Off</div>
        <div class="kpi-value"><span class="pill ${approved ? "pill-ok" : "pill-warn"}">${escapeHtml(review.release_verdict)}</span></div>
      </div>
    </div>

    ${bars}

    <div class="panel">
      <div class="panel-header"><h2>Full Executive Review</h2></div>
      <div class="agent-body">${renderMarkdown(reviewTimeline?.output || "")}</div>
    </div>
  `;
}

function renderAllViews(run) {
  state.activeRun = run;
  updatePipelineBar(run);
  renderPreview(run);
  renderFeed(run);
  renderCodeExplorer(run);
  renderQaDashboard(run);
  renderReviewDashboard(run);

  const isRunning = run?.status === "running";
  els.launchBtn.disabled = isRunning;
  els.cancelBtn.disabled = !isRunning;
  const hasOutput = Boolean(run && run.timeline && run.timeline.length);
  els.exportMdBtn.disabled = !hasOutput;
  els.exportZipBtn.disabled = !(run?.files?.length);
}

async function fetchJson(url, options) {
  const resp = await fetch(url, options);
  const data = await resp.json();
  if (!resp.ok) throw new Error(data.error || `HTTP ${resp.status}`);
  return data;
}

async function loadHistory() {
  try {
    const { runs } = await fetchJson("/api/runs");
    if (!runs.length) {
      els.historyList.innerHTML = '<li class="history-empty">No runs yet. Launch a team above!</li>';
      return;
    }
    els.historyList.innerHTML = "";
    for (const r of runs) {
      const li = document.createElement("li");
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `history-item ${r.id === state.activeRunId ? "active" : ""}`;
      const score = r.overall_score != null ? `${r.overall_score}/100` : r.status;
      btn.innerHTML = `
        <div class="history-title">${escapeHtml(r.goal)}</div>
        <div class="history-meta"><span>${escapeHtml(r.qa_verdict || r.status)}</span><span>${escapeHtml(score)}</span></div>
      `;
      btn.addEventListener("click", () => openRun(r.id));
      li.appendChild(btn);
      els.historyList.appendChild(li);
    }
  } catch (err) {
    console.error("Failed loading history", err);
  }
}

async function openRun(runId) {
  if (state.eventSource) {
    state.eventSource.close();
    state.eventSource = null;
  }
  state.activeRunId = runId;
  state.selectedFilePath = null;
  const { run } = await fetchJson(`/api/runs/${runId}`);
  renderAllViews(run);
  loadHistory();
  if (run.status === "running") {
    attachStream(runId);
  }
}

function attachStream(runId) {
  if (state.eventSource) state.eventSource.close();
  const es = new EventSource(`/api/runs/${runId}/stream`);
  state.eventSource = es;

  es.onmessage = async (msg) => {
    const evt = JSON.parse(msg.data);
    if (!state.activeRun || state.activeRun.id !== runId) return;

    if (evt.type === "stage_start") {
      state.activeRun.stages[evt.role] = { status: "running", output: "", duration_ms: 0, cycle: evt.cycle };
      const existing = state.activeRun.timeline.find((t) => t.id === evt.entry_id);
      if (!existing) {
        state.activeRun.timeline.push({
          id: evt.entry_id,
          role: evt.role,
          cycle: evt.cycle,
          provider: evt.provider,
          model: evt.model,
          status: "running",
          output: "",
          duration_ms: 0,
        });
      }
      renderAllViews(state.activeRun);
    } else if (evt.type === "stage_chunk") {
      const entry = state.activeRun.timeline.find((t) => t.id === evt.entry_id);
      if (entry) entry.output += evt.chunk;
      state.activeRun.stages[evt.role].output += evt.chunk;
      const bodyEl = document.querySelector(`#card-${evt.entry_id} .agent-body`);
      if (bodyEl) bodyEl.innerHTML = renderMarkdown(entry.output);
      else renderFeed(state.activeRun);
    } else if (evt.type === "stage_done") {
      const entry = state.activeRun.timeline.find((t) => t.id === evt.entry_id);
      if (entry) {
        entry.status = "done";
        entry.duration_ms = evt.duration_ms;
      }
      state.activeRun.stages[evt.role].status = "done";
      state.activeRun.stages[evt.role].duration_ms = evt.duration_ms;
      renderAllViews(state.activeRun);
    } else if (evt.type === "artifacts_updated") {
      state.activeRun.files = evt.files;
      renderCodeExplorer(state.activeRun);
      renderPreview(state.activeRun, true);
      els.exportZipBtn.disabled = !(evt.files && evt.files.length);
    } else if (evt.type === "qa_updated") {
      state.activeRun.qa = evt.qa;
      renderQaDashboard(state.activeRun);
      renderCodeExplorer(state.activeRun);
    } else if (evt.type === "review_updated") {
      state.activeRun.review = evt.review;
      renderReviewDashboard(state.activeRun);
    } else if (evt.type === "run_complete" || evt.type === "run_error") {
      state.activeRun.status = evt.status;
      if (evt.error) state.activeRun.error = evt.error;
      es.close();
      state.eventSource = null;
      const latest = await fetchJson(`/api/runs/${runId}`);
      renderAllViews(latest.run);
      renderPreview(latest.run, true);
      loadHistory();

      // Automatically switch to the "Browse App" tab to show what was built!
      const previewTabBtn = document.querySelector('.tab-btn[data-tab="preview"]');
      if (previewTabBtn) previewTabBtn.click();
    }
  };

  es.onerror = () => {
    if (state.activeRun?.status !== "running") {
      es.close();
    }
  };
}

async function launchRun() {
  els.formError.hidden = true;
  const goal = els.goalInput.value.trim();
  if (!goal) {
    els.formError.textContent = "Please enter a project goal before launching.";
    els.formError.hidden = false;
    return;
  }

  for (const role of ROLE_DEFS) {
    const cfg = state.roleConfigs[role.id];
    const prov = state.providers.find((p) => p.id === cfg.provider);
    if (prov?.requires_key && !(cfg.api_key || getStoredKey(cfg.provider))) {
      els.formError.textContent = `${role.label} uses ${prov.name}, which needs an API key (or switch it to Built-in Studio Simulator).`;
      els.formError.hidden = false;
      return;
    }
  }

  const modelsPayload = {};
  for (const role of ROLE_DEFS) {
    const cfg = state.roleConfigs[role.id];
    modelsPayload[role.id] = {
      ...cfg,
      api_key: cfg.api_key || getStoredKey(cfg.provider),
    };
  }

  try {
    els.launchBtn.disabled = true;
    const { run_id } = await fetchJson("/api/runs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        goal,
        constraints: els.constraintsInput.value.trim(),
        auto_fix: els.autoFixToggle.checked,
        models: modelsPayload,
      }),
    });
    await openRun(run_id);
  } catch (err) {
    els.launchBtn.disabled = false;
    els.formError.textContent = err.message;
    els.formError.hidden = false;
  }
}

function setupTabs() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => {
        b.classList.remove("active");
        b.setAttribute("aria-selected", "false");
      });
      document.querySelectorAll(".tab-content").forEach((c) => {
        c.classList.remove("active");
        c.setAttribute("hidden", "");
      });
      btn.classList.add("active");
      btn.setAttribute("aria-selected", "true");
      const panel = document.getElementById(`tab-${btn.dataset.tab}`);
      if (panel) {
        panel.classList.add("active");
        panel.removeAttribute("hidden");
      }
    });
  });
}

function setupViewportControls() {
  document.querySelectorAll(".viewport-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".viewport-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const vp = btn.dataset.vp;
      els.appPreviewFrame.style.width = vp;
      if (vp === "100%") {
        els.appPreviewFrame.style.border = "none";
        els.appPreviewFrame.style.borderRadius = "0";
        els.appPreviewFrame.style.margin = "0";
      } else {
        els.appPreviewFrame.style.border = "1px solid var(--border-hover)";
        els.appPreviewFrame.style.borderRadius = "12px";
        els.appPreviewFrame.style.margin = "16px auto";
      }
    });
  });

  els.openNewTabBtn.addEventListener("click", () => {
    if (state.activeRunId) {
      window.open(`/preview/${state.activeRunId}`, "_blank");
    }
  });

  els.refreshPreviewBtn.addEventListener("click", () => {
    if (state.activeRunId && els.appPreviewFrame) {
      els.appPreviewFrame.src = `/preview/${state.activeRunId}?t=${Date.now()}`;
    }
  });
}

async function bootstrap() {
  setupTabs();
  setupViewportControls();
  initRoleDefaults();

  try {
    const [health, provData, presetData] = await Promise.all([
      fetchJson("/api/health"),
      fetchJson("/api/providers"),
      fetchJson("/api/presets"),
    ]);
    els.serverBadge.textContent = health.ok ? "Studio Ready" : "Degraded";
    els.serverBadge.className = "pill pill-ok";
    state.providers = provData.providers || [];
    state.presets = presetData.presets || [];
    renderPresets();
    renderRoleCards();
    if (state.presets.length > 0 && !els.goalInput.value) {
      els.goalInput.value = state.presets[0].prompt;
      els.constraintsInput.value = state.presets[0].constraints;
    }
    await loadHistory();
  } catch (err) {
    els.serverBadge.textContent = "Server Offline";
    els.serverBadge.className = "pill pill-fail";
    els.formError.textContent = `Could not connect to backend: ${err.message}`;
    els.formError.hidden = false;
  }

  els.launchBtn.addEventListener("click", launchRun);
  els.cancelBtn.addEventListener("click", async () => {
    if (state.activeRunId) {
      await fetchJson(`/api/runs/${state.activeRunId}/cancel`, { method: "POST" });
    }
  });
  els.refreshHistoryBtn.addEventListener("click", loadHistory);
  els.copyCodeBtn.addEventListener("click", async () => {
    await navigator.clipboard.writeText(els.codeContent.textContent || "");
    els.copyCodeBtn.textContent = "Copied!";
    setTimeout(() => (els.copyCodeBtn.textContent = "Copy Code"), 1400);
  });
  els.exportMdBtn.addEventListener("click", () => {
    if (state.activeRunId) window.location.href = `/api/runs/${state.activeRunId}/export?format=markdown`;
  });
  els.exportZipBtn.addEventListener("click", () => {
    if (state.activeRunId) window.location.href = `/api/runs/${state.activeRunId}/export?format=zip`;
  });
}

bootstrap();
