import {
  animateCodeViewerChange,
  animateCollabElements,
  animateConstraintsToggle,
  animateLandingDrawerItems,
  animateLandingEntrance,
  animateReviewDossier,
  animateScreenSwitch,
  animateTabSwitch,
  animateViewportSwitch,
  closeModalAnimated,
  initMicroInteractions,
  initTabIndicator,
  openModalAnimated,
  setPreviewEmptyAnimation,
  showToastAnimated,
  syncStepBadgeAnimation,
} from "./animations.js";

const ROLE_DEFS = [
  { id: "researcher", step: "1", label: "Researcher", defaultModel: "sim-research-pro" },
  { id: "coder", step: "2", label: "Coder", defaultModel: "sim-coder-sonnet" },
  { id: "qa", step: "3", label: "QA Engineer", defaultModel: "sim-qa-sentinel" },
  { id: "reviewer", step: "4", label: "Project Reviewer", defaultModel: "sim-reviewer-opus" },
];

const state = {
  providers: [],
  presets: [],
  runs: [],
  roleConfigs: {},
  activeRunId: null,
  activeRun: null,
  selectedFilePath: null,
  eventSource: null,
  showAllRuns: false,
  navHistory: [],
  navIndex: -1,
  landingDrawerMode: "projects",
  seenCollabIds: new Set(),
  lastAnimatedReviewKey: null,
  activeTab: "preview",
  pendingWorkspaceName: "",
  pendingWorkspacePath: "",
  pendingAfterFolderAction: null,
  codeEditorDirty: false,
};

const els = {
  // Screen containers
  landingView: document.getElementById("landing-view"),
  workspaceView: document.getElementById("workspace-view"),

  // Screen 1 (Landing)
  landingComposerForm: document.getElementById("landing-composer-form"),
  landingPromptInput: document.getElementById("landing-prompt-input"),
  landingConstraintsWrap: document.getElementById("landing-constraints-wrap"),
  landingConstraintsInput: document.getElementById("landing-constraints-input"),
  landingFastmodeCheckbox: document.getElementById("landing-fastmode-checkbox"),
  landingAutofixCheckbox: document.getElementById("landing-autofix-checkbox"),
  btnToggleLandingConstraints: document.getElementById("btn-toggle-landing-constraints"),
  btnLandingModels: document.getElementById("btn-landing-models"),
  btnLandingAgentPill: document.getElementById("btn-landing-agent-pill"),
  landingAgentBadge: document.getElementById("landing-agent-badge"),
  btnOpenWorkspace: document.getElementById("btn-open-workspace"),
  btnLandingCollapse: document.getElementById("btn-landing-collapse"),
  btnStartExploring: document.getElementById("btn-start-exploring"),
  btnCreateNewProject: document.getElementById("btn-create-new-project"),
  btnOpenExistingProject: document.getElementById("btn-open-existing-project"),
  cardMyProjects: document.getElementById("card-my-projects"),
  cardAiModels: document.getElementById("card-ai-models"),
  cardWorkbench: document.getElementById("card-workbench"),
  landingDrawerPanel: document.getElementById("landing-drawer-panel"),
  landingDrawerTitle: document.getElementById("landing-drawer-title"),
  landingDrawerCount: document.getElementById("landing-drawer-count"),
  landingDrawerList: document.getElementById("landing-drawer-list"),

  // Screen 2 (Workspace)
  btnBackHome: document.getElementById("btn-back-home"),
  btnExportDossier: document.getElementById("btn-export-dossier"),
  btnDownloadZip: document.getElementById("btn-download-zip"),
  btnModelsConfig: document.getElementById("btn-models-config"),
  modelsModal: document.getElementById("models-modal"),
  btnCloseModels: document.getElementById("btn-close-models"),
  btnSaveModels: document.getElementById("btn-save-models"),
  quickProviderSelect: document.getElementById("quick-provider-select"),
  quickApikeyWrap: document.getElementById("quick-apikey-wrap"),
  quickApikeyInput: document.getElementById("quick-apikey-input"),
  btnApplyAllModels: document.getElementById("btn-apply-all-models"),
  roleCardsModal: document.getElementById("role-cards-modal"),
  setupForm: document.getElementById("project-setup-body"),
  projectSetupCard: document.getElementById("project-setup-card"),
  projectChatCard: document.getElementById("project-chat-card"),
  projectChatFeed: document.getElementById("project-chat-feed"),
  projectChatForm: document.getElementById("project-chat-form"),
  projectChatInput: document.getElementById("project-chat-input"),
  btnChatSend: document.getElementById("btn-chat-send"),
  btnChatStop: document.getElementById("btn-chat-stop"),
  btnChatSaveFolder: document.getElementById("btn-chat-save-folder"),
  btnChatNewProject: document.getElementById("btn-chat-new-project"),
  chatError: document.getElementById("chat-error"),
  workspaceFolderStatus: document.getElementById("workspace-folder-status"),
  btnNewProject: document.getElementById("btn-new-project"),
  btnCreateFolder: document.getElementById("btn-create-folder"),
  btnCreateFolderLabel: document.getElementById("btn-create-folder-label"),
  btnCopyFolderPath: document.getElementById("btn-copy-folder-path"),
  toggleSetupBtn: document.getElementById("toggle-setup-btn"),
  toggleSetupIcon: document.getElementById("toggle-setup-icon"),
  promptInput: document.getElementById("prompt-input"),
  constraintsInput: document.getElementById("constraints-input"),
  fastmodeCheckbox: document.getElementById("fastmode-checkbox"),
  autofixCheckbox: document.getElementById("autofix-checkbox"),
  btnBuildApp: document.getElementById("btn-build-app"),
  btnBuildLabel: document.getElementById("btn-build-label"),
  btnStopRun: document.getElementById("btn-stop-run"),
  formError: document.getElementById("form-error"),
  recentRunsList: document.getElementById("recent-runs-list"),
  btnViewAllRuns: document.getElementById("btn-view-all-runs"),
  viewAllLabel: document.getElementById("view-all-label"),
  previewUrl: document.getElementById("preview-url"),
  previewEmpty: document.getElementById("preview-empty-state"),
  previewFrame: document.getElementById("preview-app-frame"),
  btnNavBack: document.getElementById("btn-nav-back"),
  btnNavForward: document.getElementById("btn-nav-forward"),
  btnNavRefresh: document.getElementById("btn-nav-refresh"),
  btnStageRefresh: document.getElementById("btn-stage-refresh"),
  btnOpenNewTab: document.getElementById("btn-open-new-tab"),
  collabFeed: document.getElementById("collab-feed"),
  codeFilesBar: document.getElementById("code-files-bar"),
  codeViewer: document.getElementById("code-viewer"),
  codeWorkspacePath: document.getElementById("code-workspace-path"),
  btnCodeSaveFolder: document.getElementById("btn-code-save-folder"),
  btnNewFile: document.getElementById("btn-new-file"),
  btnSaveFile: document.getElementById("btn-save-file"),
  btnCopyCode: document.getElementById("btn-copy-code"),
  copyCodeLabel: document.getElementById("copy-code-label"),
  folderModal: document.getElementById("folder-modal"),
  folderModalForm: document.getElementById("folder-modal-form"),
  folderNameInput: document.getElementById("folder-name-input"),
  folderParentInput: document.getElementById("folder-parent-input"),
  folderModalError: document.getElementById("folder-modal-error"),
  btnCloseFolderModal: document.getElementById("btn-close-folder-modal"),
  btnCancelFolderModal: document.getElementById("btn-cancel-folder-modal"),
  btnSubmitFolderModal: document.getElementById("btn-submit-folder-modal"),
  newProjectModal: document.getElementById("new-project-modal"),
  newProjectFileCount: document.getElementById("new-project-file-count"),
  btnSaveThenNew: document.getElementById("btn-save-then-new"),
  btnDiscardStartNew: document.getElementById("btn-discard-start-new"),
  btnCancelNewProject: document.getElementById("btn-cancel-new-project"),
  btnCloseNewProjectModal: document.getElementById("btn-close-new-project-modal"),
  newFileModal: document.getElementById("new-file-modal"),
  newFileForm: document.getElementById("new-file-form"),
  newFilePathInput: document.getElementById("new-file-path-input"),
  newFileError: document.getElementById("new-file-error"),
  btnCloseNewFileModal: document.getElementById("btn-close-new-file-modal"),
  btnCancelNewFile: document.getElementById("btn-cancel-new-file"),
  workbenchActiveProject: document.getElementById("workbench-active-project"),
  fileCountBadge: document.getElementById("file-count-badge"),
  qaTabBadge: document.getElementById("qa-tab-badge"),
  reviewTabBadge: document.getElementById("review-tab-badge"),
  qaReport: document.getElementById("qa-report"),
  reviewDossier: document.getElementById("review-dossier"),
  toastEl: document.getElementById("studio-toast"),
  toastMsg: document.getElementById("studio-toast-msg"),
};

function showToast(message) {
  showToastAnimated(els.toastEl, els.toastMsg, message);
}

function showScreen(screen) {
  if (screen === "workspace") {
    els.landingView.setAttribute("hidden", "");
    els.workspaceView.removeAttribute("hidden");
    window.scrollTo({ top: 0, behavior: "instant" });
    document.title = state.activeRun?.goal
      ? `${state.activeRun.goal.slice(0, 40)} — AgentHQ Workbench`
      : "AgentHQ Workbench — Multi-AI Collaboration";
    animateScreenSwitch("workspace", els.workspaceView);
    const hasFiles = Boolean(state.activeRun?.files?.length);
    setPreviewEmptyAnimation(!hasFiles);
  } else {
    els.workspaceView.setAttribute("hidden", "");
    els.landingView.removeAttribute("hidden");
    window.scrollTo({ top: 0, behavior: "instant" });
    document.title = "AgentHQ — Multi-AI Collaboration";
    setPreviewEmptyAnimation(false);
    animateScreenSwitch("landing", els.landingView);
  }
}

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
      if (cells.every((c) => /^[-:]+$/.test(c))) continue;
      if (!inTable) {
        inTable = true;
        html.push("<table><thead><tr>");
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
  if (value) sessionStorage.setItem(`synapse_key_${provider}`, value);
  else sessionStorage.removeItem(`synapse_key_${provider}`);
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

function renderRoleCardsModal() {
  els.roleCardsModal.innerHTML = "";
  for (const role of ROLE_DEFS) {
    const cfg = state.roleConfigs[role.id];
    const activeProv = state.providers.find((p) => p.id === cfg.provider) || state.providers[0];
    const providerOptions = state.providers
      .map((p) => `<option value="${escapeHtml(p.id)}" ${p.id === cfg.provider ? "selected" : ""}>${escapeHtml(p.name)}</option>`)
      .join("");
    const modelOptions = (activeProv?.models || [])
      .map((m) => `<option value="${escapeHtml(m.id)}" ${m.id === cfg.model ? "selected" : ""}>${escapeHtml(m.label)}</option>`)
      .join("");

    const card = document.createElement("div");
    card.className = "p-gutter-lg rounded-md border border-outline-variant bg-surface flex flex-col gap-gutter-sm";
    card.innerHTML = `
      <div class="flex items-center justify-between">
        <div class="flex items-center gap-2">
          <span class="inline-flex items-center justify-center w-6 h-6 rounded-full bg-primary text-on-primary font-label text-label-sm">${role.step}</span>
          <span class="font-label text-label-lg text-on-surface">${escapeHtml(role.label)}</span>
        </div>
        <span class="font-mono text-mono-sm text-on-surface-variant">${escapeHtml(cfg.model)}</span>
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-gutter-sm">
        <label class="flex flex-col gap-1">
          <span class="font-label text-label-sm text-on-surface-variant">Provider</span>
          <select data-role="${role.id}" data-field="provider" class="appearance-none pr-8 rounded border border-outline-variant bg-surface-container-lowest px-2.5 py-1.5 text-body-sm text-on-surface focus:border-primary focus:ring-1 focus:ring-primary">${providerOptions}</select>
        </label>
        <label class="flex flex-col gap-1">
          <span class="font-label text-label-sm text-on-surface-variant">Model Preset</span>
          <select data-role="${role.id}" data-field="modelPreset" class="appearance-none pr-8 rounded border border-outline-variant bg-surface-container-lowest px-2.5 py-1.5 text-body-sm text-on-surface focus:border-primary focus:ring-1 focus:ring-primary">${modelOptions}</select>
        </label>
      </div>
      <label class="flex flex-col gap-1">
        <span class="font-label text-label-sm text-on-surface-variant">Model ID</span>
        <input type="text" data-role="${role.id}" data-field="model" autocomplete="off" spellcheck="false" value="${escapeHtml(cfg.model)}" class="rounded border border-outline-variant bg-surface-container-lowest px-2.5 py-1.5 text-mono-sm font-mono text-on-surface focus:border-primary focus:ring-1 focus:ring-primary" />
      </label>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-gutter-sm" ${cfg.provider === "simulated" ? "hidden" : ""}>
        <label class="flex flex-col gap-1">
          <span class="font-label text-label-sm text-on-surface-variant">API Key (session-only)</span>
          <input type="password" data-role="${role.id}" data-field="api_key" autocomplete="off" placeholder="Enter API key…" value="${escapeHtml(cfg.api_key || getStoredKey(cfg.provider))}" class="rounded border border-outline-variant bg-surface-container-lowest px-2.5 py-1.5 text-body-sm text-on-surface focus:border-primary focus:ring-1 focus:ring-primary" />
        </label>
        <label class="flex flex-col gap-1">
          <span class="font-label text-label-sm text-on-surface-variant">Base URL (optional)</span>
          <input type="text" data-role="${role.id}" data-field="base_url" autocomplete="off" spellcheck="false" placeholder="${escapeHtml(activeProv?.default_base_url || "")}" value="${escapeHtml(cfg.base_url)}" class="rounded border border-outline-variant bg-surface-container-lowest px-2.5 py-1.5 text-mono-sm font-mono text-on-surface focus:border-primary focus:ring-1 focus:ring-primary" />
        </label>
      </div>
    `;

    card.querySelectorAll("select, input").forEach((input) => {
      input.addEventListener("change", (e) => handleRoleFieldChange(e.target));
      if (input.tagName === "INPUT") input.addEventListener("input", (e) => handleRoleFieldChange(e.target));
    });
    els.roleCardsModal.appendChild(card);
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
    if (prov && prov.models.length > 0) cfg.model = prov.models[0].id;
    cfg.api_key = getStoredKey(cfg.provider);
    cfg.base_url = "";
    renderRoleCardsModal();
    return;
  }
  if (field === "modelPreset") {
    cfg.model = target.value;
    renderRoleCardsModal();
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
  if (els.landingAgentBadge) {
    const coderCfg = state.roleConfigs.coder || {};
    const isReal = coderCfg.provider && coderCfg.provider !== "simulated";
    els.landingAgentBadge.textContent = isReal ? coderCfg.provider.toUpperCase() : "OFFLINE SIM";
    els.landingAgentBadge.className = isReal
      ? "px-1.5 py-0.5 rounded bg-primary-95 text-primary font-label text-[10px]"
      : "px-1.5 py-0.5 rounded bg-surface-container text-on-surface-variant font-label text-[10px]";
  }
}

function renderQuickConnectControls() {
  if (!els.quickProviderSelect || !state.providers.length) return;
  const currentProv = state.roleConfigs.coder?.provider || "simulated";
  els.quickProviderSelect.innerHTML = state.providers
    .map((p) => {
      const tag = p.available && p.id !== "simulated" ? " (Ready)" : "";
      return `<option value="${escapeHtml(p.id)}" ${p.id === currentProv ? "selected" : ""}>${escapeHtml(p.name)}${tag}</option>`;
    })
    .join("");
  const prov = state.providers.find((p) => p.id === els.quickProviderSelect.value);
  if (els.quickApikeyWrap) {
    els.quickApikeyWrap.hidden = !prov?.requires_key;
    if (els.quickApikeyInput && prov?.requires_key) {
      els.quickApikeyInput.value = getStoredKey(prov.id);
      els.quickApikeyInput.placeholder = prov.available ? "Using server env key (or override)…" : "Paste API key…";
    }
  }
}

function applyProviderToAllRoles(providerId, apiKey = "") {
  const prov = state.providers.find((p) => p.id === providerId);
  if (!prov) return;
  if (apiKey) setStoredKey(providerId, apiKey);
  const resolvedKey = apiKey || getStoredKey(providerId);
  for (const role of ROLE_DEFS) {
    const defaultModel =
      providerId === "simulated"
        ? role.defaultModel
        : prov.models?.[0]?.id || state.roleConfigs[role.id].model;
    state.roleConfigs[role.id] = {
      ...state.roleConfigs[role.id],
      provider: providerId,
      model: defaultModel,
      api_key: resolvedKey,
      base_url: "",
    };
  }
  renderRoleCardsModal();
}

function renderLandingDrawer() {
  els.landingDrawerList.innerHTML = "";
  els.landingDrawerTitle.textContent = "Recent Projects";
  els.landingDrawerCount.textContent = String(state.runs.length);

  if (!state.runs.length) {
    els.landingDrawerList.innerHTML =
      '<div class="col-span-full text-body-sm text-on-surface-variant py-2">No saved projects yet. Describe any app above to build it directly.</div>';
    return;
  }

  for (const r of state.runs.slice(0, 8)) {
    const verdict = r.qa_verdict || (r.status === "completed" ? "PASS" : r.status.toUpperCase());
    const badgeCls =
      verdict === "PASS"
        ? "bg-success-container text-on-success-container"
        : "bg-error-container text-on-error-container";
    const score = r.overall_score != null ? `${r.overall_score}/100` : r.status;

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className =
      "text-left p-3 rounded-lg border border-outline-variant/80 bg-surface hover:border-primary hover:bg-primary-99 flex items-center justify-between gap-3 transition-colors duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary";
    btn.innerHTML = `
      <div class="min-w-0 flex items-center gap-2.5">
        <span class="px-2 py-0.5 rounded font-label text-label-sm shrink-0 ${badgeCls}">${escapeHtml(verdict)}</span>
        <span class="font-body text-body-md text-on-surface truncate">${escapeHtml(r.goal)}</span>
      </div>
      <div class="flex items-center gap-1.5 shrink-0">
        <span class="font-mono text-mono-sm text-on-surface-variant tabular-nums">${escapeHtml(score)}</span>
        <span class="material-symbols-outlined text-[16px] text-outline" aria-hidden="true">arrow_forward</span>
      </div>
    `;
    btn.addEventListener("click", async () => {
      showScreen("workspace");
      await openRun(r.id, true);
      els.promptInput.value = r.goal;
      showToast(`Opened “${r.goal.slice(0, 32)}”`);
    });
    els.landingDrawerList.appendChild(btn);
  }
  animateLandingDrawerItems(els.landingDrawerList);
}

function updatePipelineStepper(run) {
  for (const role of ROLE_DEFS) {
    const card = document.querySelector(`.agent-card[data-role="${role.id}"]`);
    const badge = document.querySelector(`[data-step-badge="${role.step}"]`);
    const statusEl = document.getElementById(`status-${role.id}`);
    const stage = run?.stages?.[role.id];
    const status = stage?.status || "idle";

    card.classList.remove("border-primary", "bg-primary-99", "border-error");
    badge.classList.remove("ring-4", "ring-primary-90", "bg-success", "bg-error", "bg-primary");

    if (status === "running") {
      card.classList.add("border-primary", "bg-primary-99");
      badge.classList.add("bg-primary", "ring-4", "ring-primary-90");
      statusEl.textContent = "Running";
    } else if (status === "done") {
      badge.classList.add("bg-success");
      const dur = stage?.duration_ms ? `${(stage.duration_ms / 1000).toFixed(1)}s` : "Done";
      statusEl.textContent = dur;
    } else if (status === "failed" || status === "cancelled") {
      card.classList.add("border-error");
      badge.classList.add("bg-error");
      statusEl.textContent = status;
    } else {
      badge.classList.add("bg-primary");
      statusEl.textContent = "";
    }
    syncStepBadgeAnimation(role.id, badge, status);
  }
}

function switchTab(target) {
  state.activeTab = target;
  const tabButtons = document.querySelectorAll(".workbench-tab");
  const tabPanels = document.querySelectorAll('[role="tabpanel"]');
  const usesFlipIndicator = !document.getElementById("workbench-tab-indicator")?.classList.contains("hidden");
  let activeTabBtn = null;
  let activePanelEl = null;

  tabButtons.forEach((btn) => {
    const isMatch = btn.dataset.tabTarget === target;
    if (isMatch) activeTabBtn = btn;
    btn.setAttribute("aria-selected", String(isMatch));
    btn.setAttribute("tabindex", isMatch ? "0" : "-1");
    if (!usesFlipIndicator) {
      btn.classList.toggle("border-primary", isMatch);
      btn.classList.toggle("border-transparent", !isMatch);
    }
    btn.classList.toggle("text-primary", isMatch);
    btn.classList.toggle("text-on-surface-variant", !isMatch);
  });
  tabPanels.forEach((panel) => {
    const isMatch = panel.id === "panel-" + target;
    if (isMatch) {
      activePanelEl = panel;
      panel.removeAttribute("hidden");
      panel.setAttribute("tabindex", "0");
    } else {
      panel.setAttribute("hidden", "");
      panel.removeAttribute("tabindex");
    }
  });
  activeTabBtn?.scrollIntoView({ block: "nearest", inline: "nearest" });
  animateTabSwitch(activeTabBtn, activePanelEl);
}

function renderPreview(run, forceReload = false) {
  const hasFiles = run?.files && run.files.length > 0;
  const isWorkspaceOpen = !els.workspaceView.hasAttribute("hidden");
  if (!run || !hasFiles) {
    els.previewEmpty.classList.remove("hidden");
    els.previewFrame.classList.add("hidden");
    els.previewUrl.textContent = `${window.location.origin}/preview/`;
    els.btnOpenNewTab.disabled = true;
    setPreviewEmptyAnimation(isWorkspaceOpen);
    return;
  }

  setPreviewEmptyAnimation(false);
  els.previewEmpty.classList.add("hidden");
  els.previewFrame.classList.remove("hidden");
  els.btnOpenNewTab.disabled = false;

  const previewUrl = `/preview/${run.id}`;
  els.previewUrl.textContent = `${window.location.origin}${previewUrl}`;

  if (forceReload || els.previewFrame.dataset.loadedRun !== run.id) {
    els.previewFrame.dataset.loadedRun = run.id;
    els.previewFrame.src = `${previewUrl}?t=${Date.now()}`;
  }
}

function renderCollaboration(run) {
  if (!run || !run.timeline?.length) {
    state.seenCollabIds.clear();
    els.collabFeed.innerHTML = `
      <div class="p-gutter-lg rounded-md border border-outline-variant bg-surface text-center">
        <p class="font-body text-body-md text-on-surface-variant">Start a build or select a Recent Run to inspect the agent collaboration transcript.</p>
      </div>`;
    return;
  }

  els.collabFeed.innerHTML = "";
  const newlyAdded = [];
  for (const item of run.timeline) {
    const roleInfo = ROLE_DEFS.find((r) => r.id === item.role) || { step: "•", label: item.role };
    const cycleLabel = item.cycle > 1 ? ` · Fix Cycle ${item.cycle}` : "";
    const durLabel = item.duration_ms ? ` · ${(item.duration_ms / 1000).toFixed(2)}s` : "";

    const card = document.createElement("div");
    card.id = `card-${item.id}`;
    card.className = "flex flex-col gap-gutter-sm p-gutter-lg rounded-md border border-outline-variant bg-surface-container-lowest";
    card.innerHTML = `
      <div class="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-outline-variant/60">
        <div class="flex items-center gap-gutter-sm">
          <span class="inline-flex items-center justify-center w-7 h-7 rounded-full bg-primary text-on-primary font-label text-label-sm shrink-0">${escapeHtml(roleInfo.step)}</span>
          <span class="font-label text-label-lg text-on-surface">${escapeHtml(roleInfo.label)}${escapeHtml(cycleLabel)}</span>
          <span class="font-mono text-mono-sm text-outline">${escapeHtml(item.provider)}:${escapeHtml(item.model)}</span>
        </div>
        <span class="font-mono text-mono-sm text-on-surface-variant">${escapeHtml(item.status)}${escapeHtml(durLabel)}</span>
      </div>
      <div class="md-content">${renderMarkdown(item.output || "_Thinking…_")}</div>
    `;
    els.collabFeed.appendChild(card);
    if (!state.seenCollabIds.has(card.id)) {
      state.seenCollabIds.add(card.id);
      newlyAdded.push(card);
    }

    if (item.role === "researcher" && item.status === "done") {
      const handoff = document.createElement("div");
      const hKey = `handoff-res-${item.id}`;
      handoff.className = "self-center px-3 py-1 rounded-full bg-primary-99 border border-primary-90 font-mono text-[11px] text-primary";
      handoff.textContent = "Research Brief handed off → Coder";
      els.collabFeed.appendChild(handoff);
      if (!state.seenCollabIds.has(hKey)) {
        state.seenCollabIds.add(hKey);
        newlyAdded.push(handoff);
      }
    }
    if (item.role === "qa" && item.status === "done" && run.timeline.some((t) => t.role === "coder" && t.cycle > item.cycle)) {
      const handoff = document.createElement("div");
      const hKey = `handoff-qa-${item.id}`;
      handoff.className = "self-center px-3 py-1 rounded-full bg-error-container/60 border border-error/25 font-mono text-[11px] text-on-error-container";
      handoff.textContent = `QA flagged Cycle ${item.cycle} defects ↺ Triggered Coder auto-fix`;
      els.collabFeed.appendChild(handoff);
      if (!state.seenCollabIds.has(hKey)) {
        state.seenCollabIds.add(hKey);
        newlyAdded.push(handoff);
      }
    }
  }

  if (run.error) {
    const errBox = document.createElement("div");
    const errKey = `err-${run.id}`;
    errBox.className = "p-gutter-md rounded-md bg-error-container text-on-error-container font-body text-body-md";
    errBox.textContent = `Pipeline stopped: ${run.error}`;
    els.collabFeed.appendChild(errBox);
    if (!state.seenCollabIds.has(errKey)) {
      state.seenCollabIds.add(errKey);
      newlyAdded.push(errBox);
    }
  }
  animateCollabElements(newlyAdded);
}

function renderCodeExplorer(run) {
  const files = run?.files || [];
  state.codeEditorDirty = false;
  if (els.btnSaveFile) els.btnSaveFile.disabled = true;
  if (els.btnNewFile) els.btnNewFile.disabled = !run;

  if (files.length > 0) {
    els.fileCountBadge.textContent = String(files.length);
    els.fileCountBadge.classList.remove("hidden");
  } else {
    els.fileCountBadge.classList.add("hidden");
  }

  if (!files.length) {
    els.codeFilesBar.innerHTML = '<span class="text-body-sm text-on-surface-variant px-1.5 py-2">No files generated yet</span>';
    els.codeViewer.value = "// Select a Recent Run or build a new application to inspect generated source code.";
    els.codeViewer.readOnly = true;
    els.btnCopyCode.disabled = true;
    return;
  }

  if (!state.selectedFilePath || !files.some((f) => f.path === state.selectedFilePath)) {
    state.selectedFilePath = files[0].path;
  }

  const staticChecks = run?.qa?.static_checks || [];
  els.codeFilesBar.innerHTML = "";

  // Group files by parent directory for VS Code / Antigravity Explorer hierarchy
  const groups = new Map();
  for (const file of files) {
    const parts = file.path.split("/");
    const dir = parts.length > 1 ? parts.slice(0, -1).join("/") : "";
    if (!groups.has(dir)) groups.set(dir, []);
    groups.get(dir).push(file);
  }
  const sortedDirs = Array.from(groups.keys()).sort((a, b) => (a === "" ? -1 : b === "" ? 1 : a.localeCompare(b)));

  for (const dir of sortedDirs) {
    if (dir) {
      const dirHeader = document.createElement("div");
      dirHeader.className = "flex items-center gap-1.5 px-1.5 pt-2 pb-0.5 text-on-surface-variant font-mono text-[11px] font-semibold";
      dirHeader.innerHTML = `<span class="material-symbols-outlined text-[14px] text-primary" aria-hidden="true">folder</span><span class="truncate">${escapeHtml(dir)}/</span>`;
      els.codeFilesBar.appendChild(dirHeader);
    }

    for (const file of groups.get(dir)) {
      const check = staticChecks.find((c) => c.file === file.path);
      const isActive = file.path === state.selectedFilePath;
      const baseName = file.path.split("/").pop();
      const btn = document.createElement("button");
      btn.type = "button";
      btn.title = file.path;
      btn.className = `code-file-btn w-full flex items-center justify-between gap-1.5 ${dir ? "pl-5 pr-2" : "px-2"} py-1.5 rounded text-left transition-colors duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
        isActive ? "bg-primary text-on-primary" : "text-on-surface hover:bg-surface-container-low"
      }`;
      const checkPill = check
        ? `<span class="text-[10px] px-1 rounded shrink-0 ${isActive ? "bg-on-primary/20 text-on-primary" : check.status === "PASS" ? "bg-success-container text-on-success-container" : "bg-error-container text-on-error-container"}">${escapeHtml(check.status)}</span>`
        : "";
      btn.innerHTML = `<span class="flex items-center gap-1.5 min-w-0"><span class="material-symbols-outlined text-[14px] shrink-0" aria-hidden="true">draft</span><span class="font-mono text-mono-sm truncate">${escapeHtml(baseName)}</span></span>${checkPill}`;
      btn.addEventListener("click", () => {
        state.selectedFilePath = file.path;
        renderCodeExplorer(state.activeRun);
        animateCodeViewerChange(els.codeViewer);
      });
      els.codeFilesBar.appendChild(btn);
    }
  }

  const active = files.find((f) => f.path === state.selectedFilePath) || files[0];
  els.codeViewer.value = active.content;
  els.codeViewer.readOnly = false;
  els.btnCopyCode.disabled = false;
}

function renderQaReport(run) {
  const qa = run?.qa;
  if (!qa) {
    els.qaTabBadge.classList.add("hidden");
    els.qaReport.innerHTML = `
      <div class="p-gutter-lg rounded-md border border-outline-variant bg-surface text-center">
        <p class="font-body text-body-md text-on-surface-variant">No QA verification run yet. Build an application or load a Recent Run.</p>
      </div>`;
    return;
  }

  els.qaTabBadge.textContent = qa.verdict;
  els.qaTabBadge.classList.remove("hidden");
  els.qaTabBadge.className = `font-mono text-[11px] px-1.5 py-0.5 rounded ${
    qa.verdict === "PASS" ? "bg-success-container text-on-success-container" : "bg-error-container text-on-error-container"
  }`;

  const verdictBadgeClass = qa.verdict === "PASS" ? "bg-success-container text-on-success-container" : "bg-error-container text-on-error-container";
  const rows = (qa.tests || [])
    .map((t) => {
      const cls = t.status === "PASS" ? "bg-success-container text-on-success-container" : "bg-error-container text-on-error-container";
      return `<tr class="border-b border-outline-variant/50">
        <td class="py-2 px-3 font-mono text-mono-sm">${escapeHtml(t.id)}</td>
        <td class="py-2 px-3 text-body-sm">${escapeHtml(t.category)}</td>
        <td class="py-2 px-3 text-body-sm text-on-surface-variant">${escapeHtml(t.assertion)}</td>
        <td class="py-2 px-3"><span class="px-2 py-0.5 rounded font-label text-label-sm ${cls}">${escapeHtml(t.status)}</span></td>
      </tr>`;
    })
    .join("");

  const staticItems = (qa.static_checks || [])
    .map((c) => `<li class="text-body-sm text-on-surface-variant"><span class="font-mono text-on-surface">${escapeHtml(c.file)}</span> — <strong>${escapeHtml(c.status)}</strong> (${escapeHtml(c.detail)})</li>`)
    .join("");

  els.qaReport.innerHTML = `
    <div class="p-gutter-lg rounded-md border border-outline-variant bg-surface flex flex-wrap items-center justify-between gap-4">
      <div>
        <div class="font-label text-label-lg text-on-surface">QA Verification Summary (Cycle ${escapeHtml(qa.cycle || 1)})</div>
        <div class="font-body text-body-sm text-on-surface-variant">Estimated coverage: <strong class="tabular-nums text-on-surface">${escapeHtml(qa.coverage)}%</strong> · Auto-fix loop: ${run.auto_fix ? "Enabled" : "Off"}</div>
      </div>
      <span class="px-2.5 py-1 rounded font-label text-label-sm ${verdictBadgeClass}">${escapeHtml(qa.verdict)}</span>
    </div>

    <div class="p-gutter-lg rounded-md border border-outline-variant bg-surface-container-lowest">
      <div class="font-label text-label-md text-on-surface mb-2">Automated Python AST Checks</div>
      <ul class="list-disc pl-5 flex flex-col gap-1">${staticItems || '<li class="text-body-sm text-on-surface-variant">No Python modules checked.</li>'}</ul>
    </div>

    <div class="rounded-md border border-outline-variant bg-surface-container-lowest overflow-hidden">
      <table class="w-full text-left border-collapse">
        <thead>
          <tr class="bg-surface-container-low border-b border-outline-variant">
            <th class="py-2.5 px-3 font-label text-label-sm text-on-surface">ID</th>
            <th class="py-2.5 px-3 font-label text-label-sm text-on-surface">Category</th>
            <th class="py-2.5 px-3 font-label text-label-sm text-on-surface">Assertion</th>
            <th class="py-2.5 px-3 font-label text-label-sm text-on-surface">Status</th>
          </tr>
        </thead>
        <tbody>${rows || '<tr><td colspan="4" class="py-4 px-3 text-body-sm text-on-surface-variant">No structured test rows parsed.</td></tr>'}</tbody>
      </table>
    </div>
  `;
}

function renderReviewDossier(run) {
  const review = run?.review;
  const reviewTimeline = (run?.timeline || []).find((t) => t.role === "reviewer");
  if (!review) {
    els.reviewTabBadge.classList.add("hidden");
    els.reviewDossier.innerHTML = `
      <div class="p-gutter-lg rounded-md border border-outline-variant bg-surface text-center">
        <p class="font-body text-body-md text-on-surface-variant">No review dossier generated yet.</p>
      </div>`;
    return;
  }

  els.reviewTabBadge.textContent = `${review.overall_score}/100`;
  els.reviewTabBadge.classList.remove("hidden");

  const bars = (review.categories || [])
    .map(
      (cat) => `
      <div class="p-gutter-md rounded-md border border-outline-variant bg-surface-container-lowest flex flex-col gap-1.5">
        <div class="flex items-center justify-between">
          <span class="font-label text-label-md text-on-surface">${escapeHtml(cat.name)}</span>
          <span class="font-mono text-mono-sm text-primary tabular-nums">${escapeHtml(cat.score)}/100</span>
        </div>
        <div class="w-full h-1.5 rounded-full bg-surface-container-low overflow-hidden">
          <div class="review-score-bar h-full bg-primary rounded-full" style="width: ${Math.min(100, Math.max(0, cat.score))}%"></div>
        </div>
        <div class="text-body-sm text-on-surface-variant md-content">${renderInlineMarkdown(cat.summary)}</div>
      </div>`
    )
    .join("");

  els.reviewDossier.innerHTML = `
    <div class="p-gutter-lg rounded-md border border-outline-variant bg-primary-99 flex flex-wrap items-center justify-between gap-3">
      <div>
        <div class="font-headline text-headline-sm text-on-surface">Release Verdict: ${escapeHtml(review.release_verdict)}</div>
        <div class="font-body text-body-sm text-on-surface-variant">End-to-end review synthesized from Research, Code, and QA results</div>
      </div>
      <span id="review-overall-score" class="font-headline text-headline-lg text-primary tabular-nums">${escapeHtml(review.overall_score)}/100</span>
    </div>
    ${bars}
    <div class="p-gutter-lg rounded-md border border-outline-variant bg-surface-container-lowest md-content">
      ${renderMarkdown(reviewTimeline?.output || "")}
    </div>
  `;

  const reviewKey = `${run.id}:${review.overall_score}:${(review.categories || []).length}`;
  if (state.lastAnimatedReviewKey !== reviewKey) {
    state.lastAnimatedReviewKey = reviewKey;
    animateReviewDossier(els.reviewDossier, review.overall_score);
  }
}

function syncWorkspaceFolderUi(run) {
  const wsName = run?.workspace_name || state.pendingWorkspaceName || "";
  const wsPath = run?.workspace_path || state.pendingWorkspacePath || "";

  if (els.workspaceFolderStatus) {
    if (wsName) {
      els.workspaceFolderStatus.textContent = `projects/${wsName}`;
      els.workspaceFolderStatus.title = wsPath || wsName;
    } else {
      els.workspaceFolderStatus.textContent = "No folder linked";
      els.workspaceFolderStatus.title = "Create a project folder to store generated code on disk";
    }
  }
  if (els.btnCreateFolderLabel) {
    if (wsPath) els.btnCreateFolderLabel.textContent = "Change / Save Folder";
    else if (run && (run.files || []).length > 0) els.btnCreateFolderLabel.textContent = "Save to Folder";
    else els.btnCreateFolderLabel.textContent = "Create Project Folder";
  }
  if (els.btnCopyFolderPath) {
    if (wsPath) els.btnCopyFolderPath.removeAttribute("hidden");
    else els.btnCopyFolderPath.setAttribute("hidden", "");
  }
  if (els.codeWorkspacePath) {
    els.codeWorkspacePath.textContent = wsPath
      ? `Folder: ${wsPath}`
      : "Workspace: in-memory (Create Folder to save on disk)";
    els.codeWorkspacePath.title = wsPath || "";
  }
}

function renderProjectChat(run) {
  if (!els.projectChatCard || !els.projectSetupCard || !els.projectChatFeed) return;

  if (!run) {
    els.projectSetupCard.removeAttribute("hidden");
    els.projectChatCard.setAttribute("hidden", "");
    return;
  }

  els.projectSetupCard.setAttribute("hidden", "");
  els.projectChatCard.removeAttribute("hidden");

  const messages =
    run.chat && run.chat.length
      ? run.chat
      : [
          { id: "init-user", role: "user", text: run.goal || "Build project" },
          ...(run.files?.length
            ? [
                {
                  id: "init-ai",
                  role: "assistant",
                  text: `Built ${run.files.length} file(s). Ask below to edit or add features.`,
                  files: run.files.map((f) => f.path),
                },
              ]
            : []),
        ];

  els.projectChatFeed.innerHTML = "";
  for (const msg of messages) {
    const isUser = msg.role === "user";
    const bubble = document.createElement("div");
    bubble.className = isUser
      ? "self-end max-w-[92%] rounded-lg px-3 py-2 bg-primary text-on-primary text-body-sm shadow-xs"
      : "self-start w-full rounded-lg px-3 py-2.5 bg-surface border border-outline-variant/80 text-on-surface text-body-sm flex flex-col gap-1.5";

    if (isUser) {
      bubble.innerHTML = `<div class="whitespace-pre-wrap break-words">${escapeHtml(msg.text)}</div>`;
    } else {
      const filesHtml =
        msg.files && msg.files.length
          ? `<div class="flex flex-wrap gap-1 pt-1">${msg.files
              .map(
                (fp) =>
                  `<button type="button" data-chat-file="${escapeHtml(fp)}" class="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-primary-99 border border-primary-90 font-mono text-[11px] text-primary hover:bg-primary-95">${escapeHtml(fp)}</button>`
              )
              .join("")}</div>`
          : "";
      bubble.innerHTML = `<div class="md-content">${renderMarkdown(msg.text)}</div>${filesHtml}`;
      bubble.querySelectorAll("[data-chat-file]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.selectedFilePath = btn.dataset.chatFile;
          renderCodeExplorer(state.activeRun);
          switchTab("code");
        });
      });
    }
    els.projectChatFeed.appendChild(bubble);
  }

  if (run.status === "running") {
    const typing = document.createElement("div");
    typing.className = "self-start flex items-center gap-2 px-3 py-2 rounded-lg bg-primary-99 border border-primary-90 text-primary text-body-sm";
    typing.innerHTML = `<span class="w-2 h-2 rounded-full bg-primary animate-pulse"></span><span>AI team is building &amp; updating files…</span>`;
    els.projectChatFeed.appendChild(typing);
  }

  els.projectChatFeed.scrollTop = els.projectChatFeed.scrollHeight;

  const isRunning = run.status === "running";
  if (els.btnChatSend) els.btnChatSend.disabled = isRunning;
  if (els.projectChatInput) els.projectChatInput.disabled = isRunning;
  if (els.btnChatStop) {
    if (isRunning) els.btnChatStop.removeAttribute("hidden");
    else els.btnChatStop.setAttribute("hidden", "");
  }
}

function renderAllViews(run) {
  state.activeRun = run;
  updatePipelineStepper(run);
  renderPreview(run);
  renderCollaboration(run);
  renderCodeExplorer(run);
  renderQaReport(run);
  renderReviewDossier(run);
  renderProjectChat(run);
  syncWorkspaceFolderUi(run);

  const isRunning = run?.status === "running";
  els.btnBuildApp.disabled = isRunning;
  els.btnBuildLabel.textContent = isRunning ? "Building…" : "Build my application";
  if (isRunning) els.btnStopRun.removeAttribute("hidden");
  else els.btnStopRun.setAttribute("hidden", "");

  if (els.workbenchActiveProject) {
    const folderTag = run?.workspace_name ? ` [${run.workspace_name}]` : "";
    els.workbenchActiveProject.textContent = run?.goal
      ? `Project · ${run.goal}${folderTag}`
      : "Workbench · New project";
  }
  if (!els.workspaceView.hasAttribute("hidden")) {
    document.title = run?.goal
      ? `${run.goal.slice(0, 40)} — AgentHQ Workbench`
      : "AgentHQ Workbench — Multi-AI Collaboration";
  }

  const hasOutput = Boolean(run && run.timeline && run.timeline.length);
  els.btnExportDossier.disabled = !hasOutput;
  els.btnDownloadZip.disabled = !(run?.files?.length);
}

async function fetchJson(url, options) {
  const resp = await fetch(url, options);
  const data = await resp.json();
  if (!resp.ok) throw new Error(data.error || `HTTP ${resp.status}`);
  return data;
}

function updateNavButtons() {
  els.btnNavBack.disabled = state.navIndex <= 0;
  els.btnNavForward.disabled = state.navIndex >= state.navHistory.length - 1;
}

async function loadHistory() {
  try {
    const { runs } = await fetchJson("/api/runs");
    state.runs = runs || [];
    renderLandingDrawer(state.landingDrawerMode);

    if (!runs.length) {
      els.recentRunsList.innerHTML = '<div class="py-3 text-body-sm text-on-surface-variant">No runs yet. Build your first app above.</div>';
      return;
    }

    const visibleRuns = state.showAllRuns ? runs : runs.slice(0, 4);
    els.viewAllLabel.textContent = state.showAllRuns ? "Show less" : "View all";
    els.recentRunsList.innerHTML = "";

    for (const r of visibleRuns) {
      const verdict = r.qa_verdict || (r.status === "completed" ? "PASS" : r.status.toUpperCase());
      const isPass = verdict === "PASS";
      const badgeCls = isPass ? "bg-success-container text-on-success-container" : "bg-error-container text-on-error-container";
      const score = r.overall_score != null ? `${r.overall_score}/100` : r.status;
      const isActive = r.id === state.activeRunId;

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `recent-run-item w-full flex items-center justify-between gap-gutter-sm py-2.5 px-2 -mx-2 rounded transition-colors duration-state-change text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
        isActive ? "bg-surface-container-low" : "hover:bg-surface-container-low"
      }`;
      btn.innerHTML = `
        <div class="flex items-center gap-gutter-sm min-w-0">
          <span class="inline-flex items-center px-2 py-0.5 rounded ${badgeCls} shrink-0">
            <span class="font-label text-label-sm">${escapeHtml(verdict)}</span>
          </span>
          <span class="font-body text-body-md text-on-surface truncate">${escapeHtml(r.goal)}</span>
        </div>
        <span class="font-body text-body-sm text-on-surface-variant tabular-nums shrink-0">${escapeHtml(score)}</span>
      `;
      btn.addEventListener("click", () => {
        openRun(r.id, true);
        showToast(`Loaded “${r.goal.slice(0, 32)}”`);
      });
      els.recentRunsList.appendChild(btn);
    }
  } catch (err) {
    console.error("Failed loading history", err);
  }
}

async function openRun(runId, recordHistory = true) {
  if (state.eventSource) {
    state.eventSource.close();
    state.eventSource = null;
  }
  if (recordHistory && state.navHistory[state.navIndex] !== runId) {
    state.navHistory = state.navHistory.slice(0, state.navIndex + 1);
    state.navHistory.push(runId);
    state.navIndex = state.navHistory.length - 1;
  }
  updateNavButtons();

  state.activeRunId = runId;
  state.selectedFilePath = null;
  state.seenCollabIds.clear();
  state.lastAnimatedReviewKey = null;
  els.previewFrame.dataset.loadedRun = "";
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
      const bodyEl = document.querySelector(`#card-${evt.entry_id} .md-content`);
      if (bodyEl) bodyEl.innerHTML = renderMarkdown(entry.output);
      else renderCollaboration(state.activeRun);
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
      els.btnDownloadZip.disabled = !(evt.files && evt.files.length);
      if (evt.files?.length) {
        if (state.activeTab !== "code") switchTab("preview");
        showToast("Live Preview ready");
      }
    } else if (evt.type === "chat_updated") {
      state.activeRun.chat = evt.chat;
      renderProjectChat(state.activeRun);
    } else if (evt.type === "workspace_synced") {
      if (evt.workspace_name) state.activeRun.workspace_name = evt.workspace_name;
      if (evt.workspace_path) state.activeRun.workspace_path = evt.workspace_path;
      syncWorkspaceFolderUi(state.activeRun);
    } else if (evt.type === "qa_updated") {
      state.activeRun.qa = evt.qa;
      renderQaReport(state.activeRun);
      renderCodeExplorer(state.activeRun);
    } else if (evt.type === "review_updated") {
      state.activeRun.review = evt.review;
      renderReviewDossier(state.activeRun);
    } else if (evt.type === "run_complete" || evt.type === "run_error") {
      state.activeRun.status = evt.status;
      if (evt.error) state.activeRun.error = evt.error;
      es.close();
      state.eventSource = null;
      const latest = await fetchJson(`/api/runs/${runId}`);
      renderAllViews(latest.run);
      renderPreview(latest.run, true);
      loadHistory();
      if (evt.type === "run_error" && evt.error) {
        if (els.chatError) {
          els.chatError.textContent = evt.error;
          els.chatError.removeAttribute("hidden");
        }
        showToast(`Build ${evt.status}: ${evt.error.slice(0, 60)}`);
      } else {
        if (state.activeTab !== "code") switchTab("preview");
        showToast(evt.status === "completed" ? "Build updated & verified" : "Pipeline finished");
      }
    }
  };

  es.onerror = () => {
    if (state.activeRun?.status !== "running") es.close();
  };
}

async function startPipelineRun(goal, constraints, autoFix, fastMode = false) {
  els.formError.setAttribute("hidden", "");
  if (!goal) {
    els.formError.textContent = "Please describe what you want to build.";
    els.formError.removeAttribute("hidden");
    els.promptInput.focus();
    return;
  }

  for (const role of ROLE_DEFS) {
    const cfg = state.roleConfigs[role.id];
    const prov = state.providers.find((p) => p.id === cfg.provider);
    if (prov?.requires_key && !prov?.available && !(cfg.api_key || getStoredKey(cfg.provider))) {
      els.formError.textContent = `${role.label} uses ${prov.name}, which needs an API key in Models settings.`;
      els.formError.removeAttribute("hidden");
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
    els.btnBuildApp.disabled = true;
    els.btnBuildLabel.textContent = "Building…";
    const { run_id } = await fetchJson("/api/runs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        goal,
        constraints,
        fast_mode: fastMode,
        auto_fix: fastMode ? false : autoFix,
        workspace_name: state.pendingWorkspaceName || "",
        workspace_path: state.pendingWorkspacePath || "",
        models: modelsPayload,
      }),
    });
    state.pendingWorkspaceName = "";
    state.pendingWorkspacePath = "";
    await openRun(run_id, true);
  } catch (err) {
    els.btnBuildApp.disabled = false;
    els.btnBuildLabel.textContent = "Build my application";
    els.formError.textContent = err.message;
    els.formError.removeAttribute("hidden");
  }
}

async function launchRun(e) {
  if (e) e.preventDefault();
  switchTab("preview");
  await startPipelineRun(
    els.promptInput.value.trim(),
    els.constraintsInput.value.trim(),
    els.autofixCheckbox.checked,
    Boolean(els.fastmodeCheckbox?.checked)
  );
}

function setupLandingScreen() {
  // Submit from Screen 1 prompt composer -> transition to Screen 2 & launch real pipeline
  els.landingComposerForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const goal = els.landingPromptInput.value.trim();
    if (!goal) {
      showToast("Describe your idea first");
      els.landingPromptInput.focus();
      return;
    }
    const constraints = els.landingConstraintsInput.value.trim();
    const fastMode = Boolean(els.landingFastmodeCheckbox?.checked);
    const autoFix = fastMode ? false : els.landingAutofixCheckbox.checked;

    els.promptInput.value = goal;
    els.constraintsInput.value = constraints;
    if (els.fastmodeCheckbox) els.fastmodeCheckbox.checked = fastMode;
    els.autofixCheckbox.checked = autoFix;

    showScreen("workspace");
    switchTab("preview");
    await startPipelineRun(goal, constraints, autoFix, fastMode);
  });

  // Enter to submit inside landing textarea (Shift+Enter for newline, IME-safe)
  els.landingPromptInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing && e.keyCode !== 229) {
      e.preventDefault();
      els.landingComposerForm.requestSubmit();
    }
  });

  els.btnToggleLandingConstraints.addEventListener("click", () => {
    const isHidden = els.landingConstraintsWrap.hasAttribute("hidden");
    animateConstraintsToggle(els.landingConstraintsWrap, isHidden);
    els.btnToggleLandingConstraints.setAttribute("aria-expanded", String(isHidden));
    if (isHidden) els.landingConstraintsInput.focus();
  });

  const openModels = () => {
    renderQuickConnectControls();
    renderRoleCardsModal();
    openModalAnimated(els.modelsModal);
  };
  els.btnLandingModels.addEventListener("click", openModels);
  els.btnLandingAgentPill.addEventListener("click", openModels);

  const goWorkspace = () => showScreen("workspace");
  els.btnOpenWorkspace.addEventListener("click", goWorkspace);
  els.btnLandingCollapse.addEventListener("click", goWorkspace);

  els.btnCreateNewProject.addEventListener("click", () => {
    els.landingPromptInput.focus();
    showToast("Describe your app and press Enter");
  });

  const jumpToProjects = () => {
    renderLandingDrawer();
    els.landingDrawerPanel.scrollIntoView({ behavior: "smooth", block: "nearest" });
  };

  els.btnOpenExistingProject.addEventListener("click", jumpToProjects);
  els.cardMyProjects.addEventListener("click", jumpToProjects);
  els.cardAiModels.addEventListener("click", openModels);
  els.cardWorkbench.addEventListener("click", goWorkspace);
  els.btnStartExploring.addEventListener("click", goWorkspace);

  document.querySelectorAll(".landing-nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.landingNav;
      if (target === "settings") {
        openModels();
        return;
      }
      if (target === "workbench") {
        goWorkspace();
        return;
      }
      document.querySelectorAll(".landing-nav-btn").forEach((b) => {
        const active = b === btn;
        b.classList.toggle("bg-primary-95/70", active);
        b.classList.toggle("text-primary", active);
        b.classList.toggle("text-on-surface-variant", !active);
        if (active) b.setAttribute("aria-current", "page");
        else b.removeAttribute("aria-current");
      });
      if (target === "projects") jumpToProjects();
      else window.scrollTo({ top: 0, behavior: "smooth" });
    });
  });

  // Screen 2 back to Screen 1 Home
  els.btnBackHome.addEventListener("click", () => {
    showScreen("landing");
    renderLandingDrawer();
  });
}

function setupControls() {
  // Collapsible Project Setup
  els.toggleSetupBtn.addEventListener("click", () => {
    const expanded = els.toggleSetupBtn.getAttribute("aria-expanded") === "true";
    els.toggleSetupBtn.setAttribute("aria-expanded", String(!expanded));
    els.setupForm.classList.toggle("hidden", expanded);
    els.toggleSetupIcon.textContent = expanded ? "expand_more" : "expand_less";
  });

  // Tab Switching + WAI-ARIA Keyboard Arrow Navigation (Modern Web Guidance)
  const workbenchTabs = Array.from(document.querySelectorAll(".workbench-tab"));
  workbenchTabs.forEach((btn, idx) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tabTarget));
    btn.addEventListener("keydown", (e) => {
      let nextIdx = null;
      if (e.key === "ArrowRight") nextIdx = (idx + 1) % workbenchTabs.length;
      else if (e.key === "ArrowLeft") nextIdx = (idx - 1 + workbenchTabs.length) % workbenchTabs.length;
      else if (e.key === "Home") nextIdx = 0;
      else if (e.key === "End") nextIdx = workbenchTabs.length - 1;
      if (nextIdx !== null) {
        e.preventDefault();
        const nextTab = workbenchTabs[nextIdx];
        switchTab(nextTab.dataset.tabTarget);
        nextTab.focus();
      }
    });
  });

  // Agent cards jump to Collaboration
  document.querySelectorAll(".agent-card").forEach((card) => {
    card.addEventListener("click", () => switchTab("collaboration"));
  });

  // Viewport Switcher
  const viewportBtns = document.querySelectorAll(".viewport-btn");
  viewportBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const vp = btn.dataset.viewport;
      viewportBtns.forEach((b) => {
        const active = b.dataset.viewport === vp;
        b.setAttribute("aria-pressed", String(active));
        b.classList.toggle("bg-primary", active);
        b.classList.toggle("text-on-primary", active);
        b.classList.toggle("text-on-surface-variant", !active);
      });
      animateViewportSwitch(els.previewFrame, () => {
        els.previewFrame.classList.remove("max-w-full", "max-w-[768px]", "max-w-[390px]", "mx-auto");
        if (vp === "tablet") els.previewFrame.classList.add("max-w-[768px]", "mx-auto");
        else if (vp === "mobile") els.previewFrame.classList.add("max-w-[390px]", "mx-auto");
        else els.previewFrame.classList.add("max-w-full");
      });
    });
  });

  // Preview Navigation & Refresh
  const reloadIframe = () => {
    if (state.activeRunId) {
      els.previewFrame.src = `/preview/${state.activeRunId}?t=${Date.now()}`;
      showToast("Preview refreshed");
    }
  };
  els.btnNavRefresh.addEventListener("click", reloadIframe);
  els.btnStageRefresh.addEventListener("click", reloadIframe);
  els.btnNavBack.addEventListener("click", () => {
    if (state.navIndex > 0) {
      state.navIndex -= 1;
      openRun(state.navHistory[state.navIndex], false);
    }
  });
  els.btnNavForward.addEventListener("click", () => {
    if (state.navIndex < state.navHistory.length - 1) {
      state.navIndex += 1;
      openRun(state.navHistory[state.navIndex], false);
    }
  });
  els.btnOpenNewTab.addEventListener("click", () => {
    if (state.activeRunId) window.open(`/preview/${state.activeRunId}`, "_blank");
  });

  // Form Submit, Ctrl/Cmd+Enter shortcut, & Stop
  els.setupForm.addEventListener("submit", launchRun);
  els.promptInput.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      els.setupForm.requestSubmit();
    }
  });
  els.btnStopRun.addEventListener("click", async () => {
    if (state.activeRunId) {
      await fetchJson(`/api/runs/${state.activeRunId}/cancel`, { method: "POST" });
      showToast("Stopping pipeline");
    }
  });

  // View All Runs toggle
  els.btnViewAllRuns.addEventListener("click", () => {
    state.showAllRuns = !state.showAllRuns;
    loadHistory();
  });

  // Exports & Copy
  els.btnExportDossier.addEventListener("click", () => {
    if (state.activeRunId) {
      window.location.href = `/api/runs/${state.activeRunId}/export?format=markdown`;
      showToast("Downloading Markdown dossier");
    }
  });
  els.btnDownloadZip.addEventListener("click", () => {
    if (state.activeRunId) {
      window.location.href = `/api/runs/${state.activeRunId}/export?format=zip`;
      showToast("Downloading project ZIP");
    }
  });
  els.btnCopyCode.addEventListener("click", async () => {
    await navigator.clipboard.writeText(els.codeViewer.value || "");
    els.copyCodeLabel.textContent = "Copied";
    showToast("Copied source code to clipboard");
    setTimeout(() => (els.copyCodeLabel.textContent = "Copy source"), 1400);
  });

  // Workspace Folder, Project Chat, New Project & Code Editor Controls
  function suggestFolderSlug(text) {
    const slug = String(text || "agenthq-project")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "")
      .slice(0, 36);
    return slug || "agenthq-project";
  }

  function resetToNewProject() {
    if (state.eventSource) {
      state.eventSource.close();
      state.eventSource = null;
    }
    state.activeRunId = null;
    state.activeRun = null;
    state.selectedFilePath = null;
    state.pendingWorkspaceName = "";
    state.pendingWorkspacePath = "";
    state.seenCollabIds.clear();
    state.lastAnimatedReviewKey = null;
    els.promptInput.value = "";
    els.constraintsInput.value = "";
    els.formError.setAttribute("hidden", "");
    els.chatError?.setAttribute("hidden", "");
    els.previewFrame.dataset.loadedRun = "";
    els.previewFrame.src = "about:blank";
    renderAllViews(null);
    loadHistory();
    switchTab("preview");
    if (!els.workspaceView.hasAttribute("hidden")) els.promptInput.focus();
    else els.landingPromptInput?.focus();
    showToast("Ready for a new project");
  }

  function openFolderModal(afterAction = null) {
    state.pendingAfterFolderAction = afterAction;
    els.folderModalError?.setAttribute("hidden", "");
    const suggested = state.activeRun?.workspace_name || suggestFolderSlug(state.activeRun?.goal || els.promptInput.value);
    if (els.folderNameInput) els.folderNameInput.value = suggested;
    if (els.btnSubmitFolderModal) {
      els.btnSubmitFolderModal.textContent = state.activeRunId ? "Create Folder & Save Code" : "Create Project Folder";
    }
    openModalAnimated(els.folderModal);
  }

  function requestNewProject() {
    const hasUnsavedBuiltProject = Boolean(state.activeRun && (state.activeRun.files || []).length > 0 && !state.activeRun.workspace_path);
    if (hasUnsavedBuiltProject && els.newProjectModal) {
      if (els.newProjectFileCount) els.newProjectFileCount.textContent = String(state.activeRun.files.length);
      openModalAnimated(els.newProjectModal);
      return;
    }
    resetToNewProject();
  }

  els.btnCreateFolder?.addEventListener("click", () => openFolderModal(null));
  els.btnChatSaveFolder?.addEventListener("click", () => openFolderModal(null));
  els.btnCodeSaveFolder?.addEventListener("click", () => openFolderModal(null));
  els.btnNewProject?.addEventListener("click", requestNewProject);
  els.btnChatNewProject?.addEventListener("click", requestNewProject);

  els.btnCopyFolderPath?.addEventListener("click", async () => {
    const p = state.activeRun?.workspace_path || state.pendingWorkspacePath || "";
    if (!p) return;
    await navigator.clipboard.writeText(p);
    showToast("Copied folder path");
  });

  const closeFolderModal = () => {
    state.pendingAfterFolderAction = null;
    closeModalAnimated(els.folderModal);
  };
  els.btnCloseFolderModal?.addEventListener("click", closeFolderModal);
  els.btnCancelFolderModal?.addEventListener("click", closeFolderModal);

  els.folderModalForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    els.folderModalError?.setAttribute("hidden", "");
    const name = els.folderNameInput?.value.trim() || "";
    const parentDir = els.folderParentInput?.value.trim() || "";
    if (!name) {
      els.folderModalError.textContent = "Please enter a folder name.";
      els.folderModalError.removeAttribute("hidden");
      return;
    }

    try {
      const nextAction = state.pendingAfterFolderAction;
      if (state.activeRunId) {
        const res = await fetchJson(`/api/runs/${state.activeRunId}/save-folder`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ name, parent_dir: parentDir }),
        });
        state.activeRun.workspace_name = res.folder_name;
        state.activeRun.workspace_path = res.folder_path;
        syncWorkspaceFolderUi(state.activeRun);
        loadHistory();
        closeModalAnimated(els.folderModal);
        state.pendingAfterFolderAction = null;
        showToast(`Saved ${res.files_written.length} file(s) to ${res.folder_name}`);
        if (nextAction === "new_project") {
          resetToNewProject();
        }
      } else {
        const res = await fetchJson("/api/projects", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ name, parent_dir: parentDir }),
        });
        state.pendingWorkspaceName = res.folder_name;
        state.pendingWorkspacePath = res.folder_path;
        syncWorkspaceFolderUi(null);
        closeModalAnimated(els.folderModal);
        state.pendingAfterFolderAction = null;
        showToast(`Created folder ${res.folder_name} — describe your app below`);
        els.promptInput.focus();
      }
    } catch (err) {
      els.folderModalError.textContent = err.message;
      els.folderModalError.removeAttribute("hidden");
    }
  });

  const closeNewProjectModal = () => closeModalAnimated(els.newProjectModal);
  els.btnCloseNewProjectModal?.addEventListener("click", closeNewProjectModal);
  els.btnCancelNewProject?.addEventListener("click", closeNewProjectModal);
  els.btnDiscardStartNew?.addEventListener("click", () => {
    closeNewProjectModal();
    resetToNewProject();
  });
  els.btnSaveThenNew?.addEventListener("click", () => {
    closeNewProjectModal();
    openFolderModal("new_project");
  });

  // Left-panel Project Chat submit
  els.projectChatForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!state.activeRunId) return;
    els.chatError?.setAttribute("hidden", "");
    const message = els.projectChatInput?.value.trim() || "";
    if (!message) return;

    const coderCfg = state.roleConfigs.coder || {};
    const prov = state.providers.find((p) => p.id === coderCfg.provider);
    if (prov?.requires_key && !prov?.available && !(coderCfg.api_key || getStoredKey(coderCfg.provider))) {
      els.chatError.textContent = `Coder uses ${prov.name}, which needs an API key in Models.`;
      els.chatError.removeAttribute("hidden");
      return;
    }

    try {
      els.projectChatInput.value = "";
      state.activeRun.status = "running";
      state.activeRun.chat = [...(state.activeRun.chat || []), { id: "pending", role: "user", text: message }];
      renderProjectChat(state.activeRun);

      await fetchJson(`/api/runs/${state.activeRunId}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message,
          coder: {
            ...coderCfg,
            api_key: coderCfg.api_key || getStoredKey(coderCfg.provider),
          },
        }),
      });
      attachStream(state.activeRunId);
    } catch (err) {
      state.activeRun.status = "completed";
      renderProjectChat(state.activeRun);
      els.chatError.textContent = err.message;
      els.chatError.removeAttribute("hidden");
    }
  });

  els.projectChatInput?.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing && e.keyCode !== 229) {
      e.preventDefault();
      els.projectChatForm?.requestSubmit();
    }
  });

  els.btnChatStop?.addEventListener("click", async () => {
    if (state.activeRunId) {
      await fetchJson(`/api/runs/${state.activeRunId}/cancel`, { method: "POST" });
      showToast("Stopping update");
    }
  });

  // Code Editor Save File & New File
  els.codeViewer?.addEventListener("input", () => {
    if (!state.activeRunId || !state.selectedFilePath) return;
    state.codeEditorDirty = true;
    if (els.btnSaveFile) els.btnSaveFile.disabled = false;
  });

  els.btnSaveFile?.addEventListener("click", async () => {
    if (!state.activeRunId || !state.selectedFilePath) return;
    try {
      const res = await fetchJson(`/api/runs/${state.activeRunId}/files`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          path: state.selectedFilePath,
          content: els.codeViewer.value,
        }),
      });
      state.activeRun.files = res.files;
      renderCodeExplorer(state.activeRun);
      renderPreview(state.activeRun, true);
      showToast(`Saved ${state.selectedFilePath}`);
    } catch (err) {
      showToast(err.message);
    }
  });

  els.btnNewFile?.addEventListener("click", () => {
    if (!state.activeRunId) return;
    els.newFileError?.setAttribute("hidden", "");
    if (els.newFilePathInput) els.newFilePathInput.value = "";
    openModalAnimated(els.newFileModal);
  });
  const closeNewFileModal = () => closeModalAnimated(els.newFileModal);
  els.btnCloseNewFileModal?.addEventListener("click", closeNewFileModal);
  els.btnCancelNewFile?.addEventListener("click", closeNewFileModal);

  els.newFileForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!state.activeRunId) return;
    els.newFileError?.setAttribute("hidden", "");
    const filePath = els.newFilePathInput?.value.trim() || "";
    if (!filePath) return;
    try {
      const res = await fetchJson(`/api/runs/${state.activeRunId}/files`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path: filePath, content: "" }),
      });
      state.activeRun.files = res.files;
      state.selectedFilePath = filePath.replace(/^\/+/, "");
      renderCodeExplorer(state.activeRun);
      closeNewFileModal();
      showToast(`Created ${state.selectedFilePath}`);
    } catch (err) {
      els.newFileError.textContent = err.message;
      els.newFileError.removeAttribute("hidden");
    }
  });

  // Models Config Modal (Native <dialog> with Safari closedby="any" fallback)
  els.btnModelsConfig.addEventListener("click", () => {
    renderQuickConnectControls();
    renderRoleCardsModal();
    openModalAnimated(els.modelsModal);
  });
  els.quickProviderSelect?.addEventListener("change", () => {
    const prov = state.providers.find((p) => p.id === els.quickProviderSelect.value);
    if (els.quickApikeyWrap) els.quickApikeyWrap.hidden = !prov?.requires_key;
    if (els.quickApikeyInput && prov?.requires_key) {
      els.quickApikeyInput.value = getStoredKey(prov.id);
      els.quickApikeyInput.placeholder = prov.available ? "Using server env key (or override)…" : "Paste API key…";
    }
  });
  els.btnApplyAllModels?.addEventListener("click", () => {
    const providerId = els.quickProviderSelect?.value;
    const key = els.quickApikeyInput?.value.trim() || "";
    applyProviderToAllRoles(providerId, key);
    const prov = state.providers.find((p) => p.id === providerId);
    showToast(`All 4 agents set to ${prov?.name || providerId}`);
  });
  const closeModels = () => closeModalAnimated(els.modelsModal);
  els.btnCloseModels.addEventListener("click", closeModels);
  els.btnSaveModels.addEventListener("click", closeModels);
  if (!("closedBy" in HTMLDialogElement.prototype)) {
    const isOutsideDialog = (e, dialog) => {
      const r = dialog.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    for (const dlg of document.querySelectorAll('dialog[closedby="any"]')) {
      let pressedOutside = false;
      dlg.addEventListener("pointerdown", (e) => {
        pressedOutside = isOutsideDialog(e, dlg);
      });
      dlg.addEventListener("pointerup", (e) => {
        if (pressedOutside && isOutsideDialog(e, dlg)) closeModalAnimated(dlg);
      });
    }
  }
}

async function bootstrap() {
  initRoleDefaults();
  setupLandingScreen();
  setupControls();
  initTabIndicator();
  initMicroInteractions();
  updateNavButtons();
  animateLandingEntrance();

  try {
    const [, provData, presetData] = await Promise.all([
      fetchJson("/api/health"),
      fetchJson("/api/providers"),
      fetchJson("/api/presets"),
    ]);
    state.providers = provData.providers || [];
    state.presets = presetData.presets || [];

    // Auto-select a real AI provider if server env key or local Ollama is available
    const preferredOrder = ["gemini", "openai", "anthropic", "openrouter", "openai_compatible"];
    const autoProv = preferredOrder.find((id) => state.providers.some((p) => p.id === id && p.available));
    if (autoProv) {
      applyProviderToAllRoles(autoProv);
      if (autoProv === "openai_compatible") {
        if (els.landingFastmodeCheckbox) els.landingFastmodeCheckbox.checked = true;
        if (els.fastmodeCheckbox) els.fastmodeCheckbox.checked = true;
      }
    }

    renderQuickConnectControls();
    renderRoleCardsModal();
    await loadHistory();
  } catch (err) {
    els.formError.textContent = `Could not connect to backend: ${err.message}`;
    els.formError.removeAttribute("hidden");
  }
}

bootstrap();
