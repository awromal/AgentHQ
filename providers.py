"""Unified multi-provider AI model adapters with streaming support."""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Callable, Iterable


PROVIDER_CATALOG = [
    {
        "id": "openrouter",
        "name": "OpenRouter (Multi-Model Hub - gpt-4o, claude-sonnet, gemini-pro)",
        "requires_key": True,
        "default_base_url": "https://openrouter.ai/api/v1",
        "models": [
            {"id": "openai/gpt-4o", "label": "OpenAI: GPT-4o"},
            {"id": "anthropic/claude-sonnet-4", "label": "Anthropic: Claude Sonnet 4"},
            {"id": "google/gemini-2.5-pro", "label": "Google: Gemini 2.5 Pro"},
            {"id": "deepseek/deepseek-r1", "label": "DeepSeek: DeepSeek R1"},
            {"id": "meta-llama/llama-3.3-70b-instruct", "label": "Meta: Llama 3.3 70B"},
        ],
    },
    {
        "id": "simulated",
        "name": "Built-in Studio Simulator (Offline / Instant / Free)",
        "requires_key": False,
        "default_base_url": "",
        "models": [
            {"id": "sim-research-pro", "label": "Sim Researcher (GPT-4o Analyst)"},
            {"id": "sim-coder-sonnet", "label": "Sim Coder (Claude Sonnet Full-Stack)"},
            {"id": "sim-qa-sentinel", "label": "Sim QA Sentinel (Gemini Pro Auditor)"},
            {"id": "sim-reviewer-opus", "label": "Sim Reviewer (Executive Architect)"},
        ],
    },
    {
        "id": "gemini",
        "name": "Google Gemini API",
        "requires_key": True,
        "default_base_url": "https://generativelanguage.googleapis.com/v1beta",
        "models": [
            {"id": "gemini-2.5-pro", "label": "Gemini 2.5 Pro"},
            {"id": "gemini-2.5-flash", "label": "Gemini 2.5 Flash"},
            {"id": "gemini-2.0-flash", "label": "Gemini 2.0 Flash"},
        ],
    },
    {
        "id": "openai",
        "name": "OpenAI",
        "requires_key": True,
        "default_base_url": "https://api.openai.com/v1",
        "models": [
            {"id": "gpt-4.1", "label": "GPT-4.1"},
            {"id": "gpt-4o", "label": "GPT-4o"},
            {"id": "gpt-4o-mini", "label": "GPT-4o mini"},
            {"id": "o3-mini", "label": "o3-mini"},
        ],
    },
    {
        "id": "anthropic",
        "name": "Anthropic Claude",
        "requires_key": True,
        "default_base_url": "https://api.anthropic.com/v1",
        "models": [
            {"id": "claude-sonnet-4-20250514", "label": "Claude Sonnet 4"},
            {"id": "claude-3-7-sonnet-latest", "label": "Claude 3.7 Sonnet"},
            {"id": "claude-3-5-haiku-latest", "label": "Claude 3.5 Haiku"},
        ],
    },
    {
        "id": "openai_compatible",
        "name": "Ollama / Local Custom OpenAI-Compatible",
        "requires_key": False,
        "default_base_url": "http://localhost:11434/v1",
        "models": [
            {"id": "qwen2.5-coder:14b", "label": "Ollama: Qwen 2.5 Coder 14B"},
            {"id": "llama3.1:8b", "label": "Ollama: Llama 3.1 8B"},
        ],
    },
]


class ProviderError(RuntimeError):
    """Raised when an AI provider call fails or is misconfigured."""


@dataclass
class ModelConfig:
    """Configuration for a single agent role's AI model."""

    provider: str = "simulated"
    model: str = "sim-research-pro"
    api_key: str = ""
    base_url: str = ""
    temperature: float = 0.3
    persona: str = ""


# ============================================================================
# Simulated Application Generators for Any User Prompt
# ============================================================================

def _build_simulated_notepad_html(cycle: int, auto_fix: bool) -> str:
    """Generate a high-performance, minimalist, distraction-free Notepad / Markdown editor in React-style architecture."""
    has_search = (cycle > 1 or not auto_fix)
    search_bar = (
        '<div class="search-box"><input id="searchNotesInput" type="text" placeholder="Search notes..." /></div>'
        if has_search
        else '<!-- Cycle 1 draft: search index pending QA review -->'
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AURA NOTES — Minimalist Markdown Notepad</title>
  <style>
    :root {{
      --bg: #000000;
      --sidebar: #09090b;
      --surface: #121214;
      --surface-hover: #18181b;
      --border: #26262a;
      --border-light: #3f3f46;
      --text: #ffffff;
      --text-muted: #a1a1aa;
      --text-dim: #71717a;
      --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      --mono: "Cascadia Code", "JetBrains Mono", Consolas, monospace;
      --serif: "Georgia", "Times New Roman", serif;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: var(--bg);
      color: var(--text);
      font-family: var(--sans);
      height: 100vh;
      display: flex;
      overflow: hidden;
    }}
    /* Sidebar */
    .sidebar {{
      width: 320px;
      min-width: 260px;
      background: var(--sidebar);
      border-right: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      height: 100%;
    }}
    .sidebar-header {{
      padding: 16px;
      border-bottom: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }}
    .brand {{
      font-size: 0.95rem;
      font-weight: 800;
      letter-spacing: -0.02em;
      display: flex;
      align-items: center;
      gap: 6px;
    }}
    .brand-badge {{
      font-size: 0.65rem;
      border: 1px solid var(--border-light);
      padding: 1px 5px;
      border-radius: 4px;
      color: var(--text-muted);
    }}
    .new-btn {{
      background: #ffffff;
      color: #000000;
      border: none;
      padding: 6px 12px;
      border-radius: 6px;
      font-size: 0.8rem;
      font-weight: 700;
      cursor: pointer;
      display: flex;
      align-items: center;
      gap: 4px;
      transition: opacity 0.15s;
    }}
    .new-btn:hover {{ opacity: 0.85; }}
    .search-box {{
      padding: 12px 16px;
      border-bottom: 1px solid var(--border);
    }}
    .search-box input {{
      width: 100%;
      background: #000000;
      border: 1px solid var(--border);
      color: #ffffff;
      padding: 7px 10px;
      border-radius: 6px;
      font-size: 0.8rem;
      outline: none;
    }}
    .search-box input:focus {{ border-color: #ffffff; }}
    .notes-list {{
      flex: 1;
      overflow-y: auto;
      padding: 10px;
      display: flex;
      flex-direction: column;
      gap: 4px;
    }}
    .note-item {{
      padding: 10px 12px;
      border-radius: 6px;
      background: transparent;
      border: 1px solid transparent;
      cursor: pointer;
      display: flex;
      flex-direction: column;
      gap: 4px;
      position: relative;
      transition: all 0.15s;
    }}
    .note-item:hover {{ background: var(--surface); }}
    .note-item.active {{
      background: var(--surface);
      border-color: var(--border-light);
    }}
    .note-item-title {{
      font-size: 0.85rem;
      font-weight: 600;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      padding-right: 20px;
    }}
    .note-item-preview {{
      font-size: 0.74rem;
      color: var(--text-dim);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    .note-item-meta {{
      font-size: 0.68rem;
      color: var(--text-muted);
      margin-top: 2px;
    }}
    .delete-note-btn {{
      position: absolute;
      top: 10px;
      right: 10px;
      background: none;
      border: none;
      color: var(--text-dim);
      cursor: pointer;
      font-size: 0.85rem;
      display: none;
    }}
    .note-item:hover .delete-note-btn {{ display: block; }}
    .delete-note-btn:hover {{ color: #ffffff; }}
    /* Main Editor Pane */
    .editor-pane {{
      flex: 1;
      display: flex;
      flex-direction: column;
      height: 100%;
      background: #000000;
      min-width: 0;
    }}
    .editor-toolbar {{
      padding: 12px 24px;
      border-bottom: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
    }}
    .tool-group {{
      display: flex;
      gap: 6px;
      align-items: center;
    }}
    .tool-btn {{
      background: var(--surface);
      border: 1px solid var(--border);
      color: var(--text-muted);
      padding: 5px 10px;
      border-radius: 6px;
      font-size: 0.76rem;
      cursor: pointer;
      font-weight: 600;
    }}
    .tool-btn:hover, .tool-btn.active {{
      background: #ffffff;
      color: #000000;
      border-color: #ffffff;
    }}
    .editor-body {{
      flex: 1;
      padding: 28px 40px;
      display: flex;
      flex-direction: column;
      overflow-y: auto;
      max-width: 860px;
      margin: 0 auto;
      width: 100%;
    }}
    .note-title-input {{
      background: transparent;
      border: none;
      color: #ffffff;
      font-size: 1.8rem;
      font-weight: 800;
      letter-spacing: -0.03em;
      outline: none;
      margin-bottom: 12px;
      width: 100%;
    }}
    .tags-row {{
      display: flex;
      gap: 6px;
      margin-bottom: 20px;
    }}
    .tag-chip {{
      font-size: 0.72rem;
      border: 1px solid var(--border);
      color: var(--text-muted);
      padding: 2px 8px;
      border-radius: 4px;
      cursor: pointer;
    }}
    .tag-chip.active {{
      background: #ffffff;
      color: #000000;
      border-color: #ffffff;
      font-weight: 700;
    }}
    .note-textarea {{
      flex: 1;
      background: transparent;
      border: none;
      color: #e4e4e7;
      font-family: inherit;
      font-size: 1rem;
      line-height: 1.7;
      outline: none;
      resize: none;
      width: 100%;
      min-height: 380px;
    }}
    .markdown-preview {{
      flex: 1;
      color: #e4e4e7;
      font-size: 1rem;
      line-height: 1.7;
      display: none;
      white-space: pre-wrap;
    }}
    .markdown-preview h1 {{ font-size: 1.6rem; margin: 16px 0 8px; }}
    .markdown-preview h2 {{ font-size: 1.3rem; margin: 14px 0 6px; }}
    .markdown-preview p {{ margin-bottom: 12px; }}
    .markdown-preview code {{ background: #18181b; padding: 2px 6px; border-radius: 4px; font-family: var(--mono); }}
    /* Bottom Bar */
    .editor-footer {{
      padding: 8px 24px;
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      font-size: 0.74rem;
      color: var(--text-dim);
      background: var(--sidebar);
    }}
    .status-indicator {{
      display: flex;
      align-items: center;
      gap: 6px;
    }}
    .status-dot {{
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: #ffffff;
    }}
    /* Toast */
    .toast {{
      position: fixed;
      bottom: 24px;
      left: 24px;
      background: #ffffff;
      color: #000000;
      padding: 10px 18px;
      border-radius: 6px;
      font-weight: 700;
      font-size: 0.82rem;
      z-index: 200;
      opacity: 0;
      transform: translateY(20px);
      transition: all 0.2s;
    }}
    .toast.show {{
      opacity: 1;
      transform: translateY(0);
    }}
  </style>
</head>
<body>
  <!-- Sidebar -->
  <aside class="sidebar">
    <div class="sidebar-header">
      <div class="brand">
        <span>AURA</span>
        <span class="brand-badge">NOTEPAD</span>
      </div>
      <button id="newNoteBtn" class="new-btn" type="button">+ New</button>
    </div>
    {search_bar}
    <div id="notesList" class="notes-list"></div>
  </aside>

  <!-- Editor Pane -->
  <main class="editor-pane">
    <header class="editor-toolbar">
      <div class="tool-group">
        <button id="viewEditBtn" class="tool-btn active" type="button">Edit</button>
        <button id="viewPreviewBtn" class="tool-btn" type="button">Preview</button>
      </div>
      <div class="tool-group">
        <span style="font-size:0.75rem; color:#71717a;">Font:</span>
        <button class="tool-btn font-btn active" data-font="sans" type="button">Sans</button>
        <button class="tool-btn font-btn" data-font="mono" type="button">Mono</button>
        <button class="tool-btn font-btn" data-font="serif" type="button">Serif</button>
      </div>
      <div class="tool-group">
        <button id="copyNoteBtn" class="tool-btn" type="button">Copy</button>
        <button id="downloadNoteBtn" class="tool-btn" type="button">Export .md</button>
      </div>
    </header>

    <div class="editor-body">
      <input id="noteTitle" class="note-title-input" type="text" placeholder="Untitled Note" />
      <div class="tags-row">
        <span class="tag-chip active">#Work</span>
        <span class="tag-chip">#Ideas</span>
        <span class="tag-chip">#Personal</span>
      </div>
      <textarea id="noteTextarea" class="note-textarea" placeholder="Start typing thoughts, Markdown, or meeting notes..."></textarea>
      <div id="markdownPreview" class="markdown-preview"></div>
    </div>

    <footer class="editor-footer">
      <div class="status-indicator">
        <span class="status-dot"></span>
        <span id="saveStatus">Saved to browser storage</span>
      </div>
      <div id="wordCountStats">0 words · 0 characters</div>
    </footer>
  </main>

  <div id="toast" class="toast">Note copied</div>

  <script>
    const INITIAL_NOTES = [
      {{
        id: 1,
        title: "Architecture & System Design",
        content: "# System Architecture Notes\\n\\n1. **Modular Decoupling**: Isolate business logic from rendering adapters.\\n2. **Defensive Validation**: Validate inputs at boundary and sanitize length bounds.\\n3. **Deterministic Testing**: Write fast unit tests covering all branch conditions.",
        date: "Today, 10:45 AM"
      }},
      {{
        id: 2,
        title: "Sprint Planning & Action Items",
        content: "# Sprint Goals\\n\\n- [x] Wire live application preview\\n- [x] Implement clean monochrome black-and-white theme\\n- [ ] Polish responsive typography\\n\\n*Review deadline:* Friday 5:00 PM.",
        date: "Yesterday"
      }},
      {{
        id: 3,
        title: "Minimalist Design Philosophy",
        content: "# Minimalist Design\\n\\nSimplicity is not the absence of clutter, that's a consequence of simplicity. Simplicity is somehow essentially describing the purpose and place of an object and product.",
        date: "Nov 24"
      }}
    ];

    let notes = INITIAL_NOTES;
    try {{
      const saved = localStorage.getItem("aura_notes");
      if (saved) notes = JSON.parse(saved) || INITIAL_NOTES;
    }} catch (_e) {{}}
    let activeNoteId = notes[0]?.id || null;
    let searchFilter = "";

    const el = id => document.getElementById(id);

    function showToast(msg) {{
      const t = el("toast");
      t.textContent = msg;
      t.classList.add("show");
      setTimeout(() => t.classList.remove("show"), 1600);
    }}

    function saveNotes() {{
      try {{
        localStorage.setItem("aura_notes", JSON.stringify(notes));
        el("saveStatus").textContent = "Saved to browser storage";
      }} catch (_e) {{
        el("saveStatus").textContent = "Saved in active session";
      }}
    }}

    function renderNotesList() {{
      const container = el("notesList");
      let list = notes;
      if (searchFilter.trim()) {{
        const q = searchFilter.toLowerCase();
        list = list.filter(n => n.title.toLowerCase().includes(q) || n.content.toLowerCase().includes(q));
      }}
      if (!list.length) {{
        container.innerHTML = '<p style="color:#71717a; text-align:center; padding:30px 10px; font-size:0.8rem;">No notes found.</p>';
        return;
      }}
      container.innerHTML = list.map(n => `
        <div class="note-item ${{n.id === activeNoteId ? "active" : ""}}" onclick="selectNote(${{n.id}})">
          <div class="note-item-title">${{escapeHtml(n.title || "Untitled")}}</div>
          <div class="note-item-preview">${{escapeHtml((n.content || "").replace(/[#*`]/g, "").slice(0, 50))}}</div>
          <div class="note-item-meta">${{n.date || "Just now"}}</div>
          <button class="delete-note-btn" onclick="event.stopPropagation(); deleteNote(${{n.id}})">✕</button>
        </div>
      `).join("");
    }}

    function escapeHtml(str) {{
      return String(str).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    }}

    function selectNote(id) {{
      activeNoteId = id;
      const note = notes.find(n => n.id === id);
      if (note) {{
        el("noteTitle").value = note.title;
        el("noteTextarea").value = note.content;
        updateWordCount();
      }}
      renderNotesList();
    }}

    function updateWordCount() {{
      const text = el("noteTextarea").value || "";
      const words = text.trim() ? text.trim().split(/\\s+/).length : 0;
      const chars = text.length;
      el("wordCountStats").textContent = `${{words}} words · ${{chars}} characters`;
    }}

    function deleteNote(id) {{
      notes = notes.filter(n => n.id !== id);
      if (activeNoteId === id) {{
        activeNoteId = notes[0]?.id || null;
      }}
      saveNotes();
      if (activeNoteId) selectNote(activeNoteId);
      else {{
        el("noteTitle").value = "";
        el("noteTextarea").value = "";
        updateWordCount();
        renderNotesList();
      }}
      showToast("Note deleted");
    }}

    function createNewNote() {{
      const newNote = {{
        id: Date.now(),
        title: "Untitled Note",
        content: "",
        date: "Just now"
      }};
      notes.unshift(newNote);
      saveNotes();
      selectNote(newNote.id);
      el("noteTitle").focus();
      showToast("New note created");
    }}

    // Event Listeners
    el("newNoteBtn").addEventListener("click", createNewNote);

    el("noteTitle").addEventListener("input", e => {{
      const note = notes.find(n => n.id === activeNoteId);
      if (note) {{
        note.title = e.target.value;
        saveNotes();
        renderNotesList();
      }}
    }});

    el("noteTextarea").addEventListener("input", e => {{
      const note = notes.find(n => n.id === activeNoteId);
      if (note) {{
        note.content = e.target.value;
        updateWordCount();
        saveNotes();
        renderNotesList();
      }}
    }});

    const searchInput = el("searchNotesInput");
    if (searchInput) {{
      searchInput.addEventListener("input", e => {{
        searchFilter = e.target.value;
        renderNotesList();
      }});
    }}

    el("viewEditBtn").addEventListener("click", () => {{
      el("viewEditBtn").classList.add("active");
      el("viewPreviewBtn").classList.remove("active");
      el("noteTextarea").style.display = "block";
      el("markdownPreview").style.display = "none";
    }});

    el("viewPreviewBtn").addEventListener("click", () => {{
      el("viewPreviewBtn").classList.add("active");
      el("viewEditBtn").classList.remove("active");
      el("noteTextarea").style.display = "none";
      el("markdownPreview").style.display = "block";
      const raw = el("noteTextarea").value || "";
      el("markdownPreview").innerHTML = escapeHtml(raw)
        .replace(/^# (.+)$/gm, "<h1>$1</h1>")
        .replace(/^## (.+)$/gm, "<h2>$1</h2>")
        .replace(/`([^`]+)`/g, "<code>$1</code>");
    }});

    document.querySelectorAll(".font-btn").forEach(btn => {{
      btn.addEventListener("click", () => {{
        document.querySelectorAll(".font-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        const font = btn.dataset.font;
        const target = el("noteTextarea");
        if (font === "mono") target.style.fontFamily = "var(--mono)";
        else if (font === "serif") target.style.fontFamily = "var(--serif)";
        else target.style.fontFamily = "var(--sans)";
      }});
    }});

    el("copyNoteBtn").addEventListener("click", () => {{
      navigator.clipboard.writeText(el("noteTextarea").value || "");
      showToast("Copied note to clipboard");
    }});

    el("downloadNoteBtn").addEventListener("click", () => {{
      const note = notes.find(n => n.id === activeNoteId) || {{ title: "Note", content: "" }};
      const blob = new Blob([note.content], {{ type: "text/markdown;charset=utf-8" }});
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${{note.title.toLowerCase().replace(/[^a-z0-9]+/g, "-") || "note"}}.md`;
      a.click();
      URL.revokeObjectURL(url);
    }});

    if (activeNoteId) selectNote(activeNoteId);
    else renderNotesList();
  </script>
</body>
</html>"""


def _build_simulated_ecommerce_html(cycle: int, auto_fix: bool) -> str:
    """Generate a complete, advanced, interactive, modern black-and-white e-commerce web application."""
    has_discount_feature = (cycle > 1 or not auto_fix)
    discount_notice = (
        '<div class="promo-box"><input id="couponInput" type="text" placeholder="Promo code (try PROMO20)" /><button id="applyCouponBtn" type="button">Apply</button></div>'
        if has_discount_feature
        else '<!-- Cycle 1 draft: coupon code handler pending QA review -->'
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AURA — Minimalist High-Performance Commerce</title>
  <style>
    :root {{
      --bg: #000000;
      --surface: #0c0c0e;
      --surface-2: #141416;
      --border: #26262a;
      --border-light: #3f3f46;
      --text: #ffffff;
      --text-muted: #a1a1aa;
      --radius: 8px;
      --font: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: var(--bg);
      color: var(--text);
      font-family: var(--font);
      min-height: 100vh;
      display: flex;
      flex-direction: column;
    }}
    header {{
      border-bottom: 1px solid var(--border);
      background: rgba(12, 12, 14, 0.95);
      position: sticky;
      top: 0;
      z-index: 50;
      backdrop-filter: blur(12px);
    }}
    .nav-container {{
      max-width: 1320px;
      margin: 0 auto;
      padding: 16px 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 20px;
    }}
    .logo {{
      font-size: 1.25rem;
      font-weight: 800;
      letter-spacing: -0.04em;
      text-transform: uppercase;
      display: flex;
      align-items: center;
      gap: 8px;
      cursor: pointer;
    }}
    .logo-badge {{
      font-size: 0.65rem;
      border: 1px solid var(--border-light);
      padding: 2px 6px;
      border-radius: 4px;
      color: var(--text-muted);
    }}
    .search-wrapper {{
      flex: 1;
      max-width: 480px;
      position: relative;
    }}
    .search-input {{
      width: 100%;
      background: var(--surface-2);
      border: 1px solid var(--border);
      color: #fff;
      padding: 10px 14px 10px 36px;
      border-radius: 999px;
      font-size: 0.85rem;
      outline: none;
      transition: border 0.2s;
    }}
    .search-input:focus {{ border-color: #fff; }}
    .search-icon {{
      position: absolute;
      left: 14px;
      top: 50%;
      transform: translateY(-50%);
      color: var(--text-muted);
      font-size: 0.8rem;
    }}
    .header-actions {{
      display: flex;
      align-items: center;
      gap: 12px;
    }}
    .cart-btn {{
      background: #ffffff;
      color: #000000;
      border: none;
      padding: 10px 18px;
      border-radius: 999px;
      font-size: 0.85rem;
      font-weight: 700;
      cursor: pointer;
      display: flex;
      align-items: center;
      gap: 8px;
      transition: transform 0.15s, opacity 0.15s;
    }}
    .cart-btn:hover {{ opacity: 0.9; transform: translateY(-1px); }}
    .cart-count {{
      background: #000000;
      color: #ffffff;
      border-radius: 999px;
      padding: 2px 7px;
      font-size: 0.72rem;
    }}
    .hero {{
      max-width: 1320px;
      margin: 28px auto 16px;
      padding: 0 24px;
      width: 100%;
    }}
    .hero-card {{
      background: linear-gradient(180deg, #18181b 0%, #0c0c0e 100%);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 40px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 24px;
    }}
    .hero-card h1 {{
      font-size: 2.2rem;
      font-weight: 800;
      letter-spacing: -0.04em;
      margin-bottom: 8px;
    }}
    .hero-card p {{
      color: var(--text-muted);
      font-size: 0.95rem;
      max-width: 540px;
      line-height: 1.5;
    }}
    .hero-pill {{
      display: inline-block;
      margin-top: 14px;
      background: #26262a;
      border: 1px solid var(--border-light);
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 0.75rem;
      color: #e4e4e7;
    }}
    .toolbar {{
      max-width: 1320px;
      margin: 16px auto;
      padding: 0 24px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 12px;
      width: 100%;
    }}
    .categories {{
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .cat-btn {{
      background: var(--surface);
      border: 1px solid var(--border);
      color: var(--text-muted);
      padding: 7px 14px;
      border-radius: 999px;
      font-size: 0.8rem;
      cursor: pointer;
      transition: all 0.15s;
    }}
    .cat-btn:hover, .cat-btn.active {{
      background: #ffffff;
      color: #000000;
      border-color: #ffffff;
      font-weight: 600;
    }}
    .sort-select {{
      background: var(--surface);
      border: 1px solid var(--border);
      color: var(--text);
      padding: 7px 12px;
      border-radius: 6px;
      font-size: 0.8rem;
      outline: none;
    }}
    .main-content {{
      max-width: 1320px;
      margin: 12px auto 40px;
      padding: 0 24px;
      flex: 1;
      width: 100%;
    }}
    .product-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
      gap: 20px;
    }}
    .product-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      overflow: hidden;
      display: flex;
      flex-direction: column;
      transition: transform 0.2s, border-color 0.2s;
      position: relative;
    }}
    .product-card:hover {{
      border-color: var(--border-light);
      transform: translateY(-2px);
    }}
    .product-media {{
      aspect-ratio: 4/3;
      background: #141416;
      display: grid;
      place-items: center;
      position: relative;
      border-bottom: 1px solid var(--border);
      font-size: 3rem;
      color: var(--text-muted);
    }}
    .product-tag {{
      position: absolute;
      top: 12px;
      left: 12px;
      background: #000000;
      border: 1px solid var(--border-light);
      color: #fff;
      font-size: 0.68rem;
      padding: 3px 8px;
      border-radius: 4px;
      font-weight: 600;
    }}
    .product-info {{
      padding: 16px;
      display: flex;
      flex-direction: column;
      flex: 1;
    }}
    .product-category {{
      font-size: 0.72rem;
      color: var(--text-muted);
      text-transform: uppercase;
      letter-spacing: 0.05em;
      margin-bottom: 4px;
    }}
    .product-title {{
      font-size: 0.98rem;
      font-weight: 700;
      margin-bottom: 6px;
      line-height: 1.35;
    }}
    .product-rating {{
      font-size: 0.75rem;
      color: #d4d4d8;
      margin-bottom: 12px;
    }}
    .product-bottom {{
      margin-top: auto;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }}
    .product-price {{
      font-size: 1.15rem;
      font-weight: 800;
    }}
    .add-btn {{
      background: #ffffff;
      color: #000000;
      border: none;
      padding: 8px 14px;
      border-radius: 6px;
      font-size: 0.8rem;
      font-weight: 700;
      cursor: pointer;
      transition: opacity 0.15s;
    }}
    .add-btn:hover {{ opacity: 0.85; }}
    .cart-drawer-overlay {{
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.75);
      z-index: 100;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.25s;
    }}
    .cart-drawer-overlay.open {{ opacity: 1; pointer-events: auto; }}
    .cart-drawer {{
      position: fixed;
      top: 0;
      right: 0;
      bottom: 0;
      width: 440px;
      max-width: 100vw;
      background: #0d0d10;
      border-left: 1px solid var(--border);
      z-index: 101;
      transform: translateX(100%);
      transition: transform 0.25s ease-out;
      display: flex;
      flex-direction: column;
    }}
    .cart-drawer.open {{ transform: translateX(0); }}
    .cart-header {{
      padding: 20px;
      border-bottom: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }}
    .close-btn {{
      background: none;
      border: 1px solid var(--border);
      color: #fff;
      width: 32px;
      height: 32px;
      border-radius: 6px;
      cursor: pointer;
      font-size: 1rem;
    }}
    .cart-items {{
      flex: 1;
      overflow-y: auto;
      padding: 20px;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }}
    .cart-item {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 12px;
      display: flex;
      gap: 12px;
      align-items: center;
    }}
    .cart-item-media {{
      width: 50px;
      height: 50px;
      border-radius: 6px;
      background: #18181b;
      display: grid;
      place-items: center;
      font-size: 1.25rem;
    }}
    .cart-item-details {{ flex: 1; min-width: 0; }}
    .cart-item-title {{ font-size: 0.85rem; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
    .cart-item-price {{ font-size: 0.82rem; color: var(--text-muted); margin-top: 3px; }}
    .qty-controls {{ display: flex; align-items: center; border: 1px solid var(--border); border-radius: 4px; overflow: hidden; }}
    .qty-btn {{ background: var(--surface-2); border: none; color: #fff; padding: 4px 8px; cursor: pointer; font-size: 0.75rem; }}
    .qty-num {{ padding: 4px 8px; font-size: 0.8rem; }}
    .remove-btn {{ background: none; border: none; color: var(--text-muted); cursor: pointer; font-size: 0.8rem; padding: 4px; }}
    .remove-btn:hover {{ color: #fff; }}
    .cart-footer {{ padding: 20px; border-top: 1px solid var(--border); background: var(--surface); }}
    .promo-box {{ display: flex; gap: 8px; margin-bottom: 14px; }}
    .promo-box input {{ flex: 1; background: #000; border: 1px solid var(--border); color: #fff; padding: 8px 12px; border-radius: 6px; font-size: 0.8rem; }}
    .promo-box button {{ background: #27272a; border: 1px solid var(--border-light); color: #fff; padding: 8px 14px; border-radius: 6px; font-size: 0.8rem; cursor: pointer; }}
    .summary-row {{ display: flex; justify-content: space-between; font-size: 0.85rem; color: var(--text-muted); margin-bottom: 6px; }}
    .summary-row.total {{ font-size: 1.1rem; font-weight: 800; color: #fff; margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--border); }}
    .checkout-btn {{ width: 100%; background: #ffffff; color: #000000; border: none; padding: 12px; border-radius: 8px; font-size: 0.95rem; font-weight: 800; cursor: pointer; margin-top: 14px; }}
    .modal-overlay {{ position: fixed; inset: 0; background: rgba(0, 0, 0, 0.85); z-index: 120; display: none; place-items: center; padding: 20px; }}
    .modal-overlay.open {{ display: grid; }}
    .modal-card {{ background: #0c0c0e; border: 1px solid var(--border); border-radius: 12px; width: 100%; max-width: 520px; padding: 24px; }}
    .field {{ margin-bottom: 12px; }}
    .field label {{ display: block; font-size: 0.75rem; color: var(--text-muted); margin-bottom: 4px; }}
    .field input {{ width: 100%; background: #000; border: 1px solid var(--border); color: #fff; padding: 8px 12px; border-radius: 6px; font-size: 0.85rem; }}
    .modal-actions {{ display: flex; gap: 10px; margin-top: 18px; }}
    .toast {{ position: fixed; bottom: 24px; left: 24px; background: #ffffff; color: #000000; padding: 12px 20px; border-radius: 8px; font-weight: 700; font-size: 0.85rem; z-index: 200; transform: translateY(100px); opacity: 0; transition: all 0.25s; }}
    .toast.show {{ transform: translateY(0); opacity: 1; }}
  </style>
</head>
<body>
  <header>
    <div class="nav-container">
      <div class="logo"><span>Aura</span><span class="logo-badge">Store</span></div>
      <div class="search-wrapper">
        <svg class="search-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>
        <input id="searchInput" class="search-input" type="text" placeholder="Search" />
      </div>
      <div class="header-actions">
        <button id="openCartBtn" class="cart-btn" type="button">
          <span>Bag</span>
          <span id="cartCountBadge" class="cart-count">0</span>
        </button>
      </div>
    </div>
  </header>
  <section class="hero">
    <div class="hero-card">
      <div>
        <h1>Precision engineered essentials</h1>
        <p>Minimalist hardware catalog with live search, category filtering, slide-out bag, promo calculation, and checkout simulation.</p>
        <span class="hero-pill">2026 Collection · Free shipping over $100</span>
      </div>
    </div>
  </section>
  <div class="toolbar">
    <div class="categories" id="categoryContainer">
      <button class="cat-btn active" data-cat="all">All</button>
      <button class="cat-btn" data-cat="audio">Audio</button>
      <button class="cat-btn" data-cat="workspace">Workspace</button>
      <button class="cat-btn" data-cat="wearables">Wearables</button>
    </div>
    <select id="sortSelect" class="sort-select">
      <option value="featured">Featured</option>
      <option value="price-asc">Price: Low to High</option>
      <option value="price-desc">Price: High to Low</option>
      <option value="rating">Top Rated</option>
    </select>
  </div>
  <main class="main-content"><div id="productGrid" class="product-grid"></div></main>
  <div id="cartOverlay" class="cart-drawer-overlay"></div>
  <aside id="cartDrawer" class="cart-drawer">
    <div class="cart-header"><h2>Shopping Bag (<span id="cartItemsQty">0</span>)</h2><button id="closeCartBtn" class="close-btn" type="button">✕</button></div>
    <div id="cartList" class="cart-items"><p style="color:#71717a; text-align:center; margin-top:40px;">Your bag is empty.</p></div>
    <div class="cart-footer">
      {discount_notice}
      <div class="summary-row"><span>Subtotal</span><span id="cartSubtotal">$0.00</span></div>
      <div class="summary-row"><span>Shipping</span><span>Free</span></div>
      <div class="summary-row" id="discountRow" style="display:none; color:#ffffff;"><span>Discount (20%)</span><span id="cartDiscount">-$0.00</span></div>
      <div class="summary-row total"><span>Total</span><span id="cartTotal">$0.00</span></div>
      <button id="checkoutBtn" class="checkout-btn" type="button">Checkout</button>
    </div>
  </aside>
  <div id="checkoutModal" class="modal-overlay">
    <div class="modal-card">
      <h2 style="font-size:1.25rem; font-weight:800; margin-bottom:6px;">Complete Order</h2>
      <p style="font-size:0.82rem; color:#a1a1aa; margin-bottom:18px;">Simulated checkout with zero external dependencies.</p>
      <form id="checkoutForm">
        <div class="field"><label>Full Name</label><input type="text" required value="Alex Mercer" /></div>
        <div class="field"><label>Shipping Address</label><input type="text" required value="100 Silicon Way, San Francisco, CA" /></div>
        <div class="field"><label>Mock Payment Method</label><input type="text" required value="4242 •••• •••• 4242" /></div>
        <div class="modal-actions">
          <button type="button" id="closeModalBtn" style="flex:1; background:#18181b; border:1px solid #27272a; color:#fff; padding:10px; border-radius:6px; cursor:pointer;">Cancel</button>
          <button type="submit" style="flex:2; background:#fff; color:#000; font-weight:800; border:none; padding:10px; border-radius:6px; cursor:pointer;">Place Order</button>
        </div>
      </form>
    </div>
  </div>
  <div id="toast" class="toast">Added to bag</div>
  <script>
    const PRODUCTS = [
      {{ id: 1, name: "Aura Studio Wireless Headphones", category: "audio", price: 299, rating: 4.9, icon: '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M3 18v-6a9 9 0 0 1 18 0v6"/><path d="M21 19a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3zM3 19a2 2 0 0 0 2 2h1a2 2 0 0 0 2-2v-3a2 2 0 0 0-2-2H3z"/></svg>', tag: "Best seller" }},
      {{ id: 2, name: "Precision CNC Matte Keyboard", category: "workspace", price: 175, rating: 4.8, icon: '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><rect width="20" height="14" x="2" y="5" rx="2"/><path d="M6 9h.01M10 9h.01M14 9h.01M18 9h.01M8 13h8"/></svg>', tag: "New" }},
      {{ id: 3, name: "Obsidian Smartwatch Ultra", category: "wearables", price: 380, rating: 4.9, icon: '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="12" cy="12" r="6"/><polyline points="12 10 12 12 13 13"/><path d="m16.13 7.66-.81-4.05a2 2 0 0 0-2-1.61h-2.68a2 2 0 0 0-2 1.61l-.78 4.05"/><path d="m7.88 16.36.8 4a2 2 0 0 0 2 1.61h2.72a2 2 0 0 0 2-1.61l.81-4.05"/></svg>', tag: "Featured" }},
      {{ id: 4, name: "Aerospace Aluminum Laptop Riser", category: "workspace", price: 65, rating: 4.7, icon: '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M20 16V7a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v9m16 0H4m16 0 1.28 2.55a1 1 0 0 1-.9 1.45H3.62a1 1 0 0 1-.9-1.45L4 16"/></svg>', tag: "Popular" }},
      {{ id: 5, name: "Ceramic Fast Wireless Charger", category: "workspace", price: 89, rating: 4.6, icon: '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/></svg>', tag: "Minimal" }},
      {{ id: 6, name: "Noise-Canceling Earbuds Pro", category: "audio", price: 169, rating: 4.8, icon: '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/></svg>', tag: "Sale" }},
    ];
    let cart = [], discountApplied = false, activeCategory = "all", searchQuery = "";
    const el = id => document.getElementById(id);
    function showToast(msg) {{ const t = el("toast"); t.textContent = msg; t.classList.add("show"); setTimeout(() => t.classList.remove("show"), 1800); }}
    function renderProducts() {{
      let list = PRODUCTS.filter(p => activeCategory === "all" || p.category === activeCategory);
      if (searchQuery.trim()) {{ const q = searchQuery.toLowerCase(); list = list.filter(p => p.name.toLowerCase().includes(q) || p.category.toLowerCase().includes(q)); }}
      const sort = el("sortSelect").value;
      if (sort === "price-asc") list.sort((a,b) => a.price - b.price);
      else if (sort === "price-desc") list.sort((a,b) => b.price - a.price);
      else if (sort === "rating") list.sort((a,b) => b.rating - a.rating);
      const grid = el("productGrid");
      if (!list.length) {{ grid.innerHTML = '<p style="color:#71717a; grid-column:1/-1; padding:40px; text-align:center;">No matching products found.</p>'; return; }}
      grid.innerHTML = list.map(p => `
        <article class="product-card">
          <div class="product-media">${{p.tag ? `<span class="product-tag">${{p.tag}}</span>` : ""}}<span>${{p.icon}}</span></div>
          <div class="product-info">
            <div class="product-category">${{p.category}}</div>
            <h3 class="product-title">${{p.name}}</h3>
            <div class="product-rating">★ ${{p.rating}} · Verified Studio Quality</div>
            <div class="product-bottom"><span class="product-price">$${{p.price.toFixed(2)}}</span><button class="add-btn" onclick="addToCart(${{p.id}})">Add to Bag</button></div>
          </div>
        </article>
      `).join("");
    }}
    function addToCart(id) {{
      const item = PRODUCTS.find(p => p.id === id);
      const existing = cart.find(c => c.id === id);
      if (existing) existing.qty += 1;
      else cart.push({{ ...item, qty: 1 }});
      updateCart();
      showToast(`Added ${{item.name}} to bag`);
      openCart();
    }}
    function updateCart() {{
      const totalQty = cart.reduce((acc, c) => acc + c.qty, 0);
      el("cartCountBadge").textContent = totalQty;
      el("cartItemsQty").textContent = totalQty;
      const subtotal = cart.reduce((acc, c) => acc + (c.price * c.qty), 0);
      let total = subtotal;
      if (discountApplied) {{
        const disc = subtotal * 0.20;
        total = subtotal - disc;
        el("discountRow").style.display = "flex";
        el("cartDiscount").textContent = `-$${{disc.toFixed(2)}}`;
      }} else el("discountRow").style.display = "none";
      el("cartSubtotal").textContent = `$${{subtotal.toFixed(2)}}`;
      el("cartTotal").textContent = `$${{total.toFixed(2)}}`;
      const listEl = el("cartList");
      if (!cart.length) {{ listEl.innerHTML = '<p style="color:#71717a; text-align:center; margin-top:40px;">Your bag is empty.</p>'; return; }}
      listEl.innerHTML = cart.map(c => `
        <div class="cart-item">
          <div class="cart-item-media">${{c.icon}}</div>
          <div class="cart-item-details"><div class="cart-item-title">${{c.name}}</div><div class="cart-item-price">$${{c.price.toFixed(2)}} each</div></div>
          <div class="qty-controls"><button class="qty-btn" onclick="changeQty(${{c.id}}, -1)">−</button><span class="qty-num">${{c.qty}}</span><button class="qty-btn" onclick="changeQty(${{c.id}}, 1)">+</button></div>
          <button class="remove-btn" onclick="removeFromCart(${{c.id}})">✕</button>
        </div>
      `).join("");
    }}
    function changeQty(id, delta) {{
      const item = cart.find(c => c.id === id);
      if (!item) return;
      item.qty += delta;
      if (item.qty <= 0) cart = cart.filter(c => c.id !== id);
      updateCart();
    }}
    function removeFromCart(id) {{ cart = cart.filter(c => c.id !== id); updateCart(); }}
    function openCart() {{ el("cartOverlay").classList.add("open"); el("cartDrawer").classList.add("open"); }}
    function closeCart() {{ el("cartOverlay").classList.remove("open"); el("cartDrawer").classList.remove("open"); }}
    el("openCartBtn").addEventListener("click", openCart);
    el("closeCartBtn").addEventListener("click", closeCart);
    el("cartOverlay").addEventListener("click", closeCart);
    el("searchInput").addEventListener("input", e => {{ searchQuery = e.target.value; renderProducts(); }});
    el("sortSelect").addEventListener("change", renderProducts);
    document.querySelectorAll(".cat-btn").forEach(btn => {{
      btn.addEventListener("click", () => {{
        document.querySelectorAll(".cat-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        activeCategory = btn.dataset.cat;
        renderProducts();
      }});
    }});
    const couponBtn = el("applyCouponBtn");
    if (couponBtn) {{
      couponBtn.addEventListener("click", () => {{
        const code = (el("couponInput").value || "").trim().toUpperCase();
        if (code === "PROMO20") {{ discountApplied = true; updateCart(); showToast("Promo PROMO20 applied: 20% discount"); }}
        else showToast("Invalid code. Try PROMO20");
      }});
    }}
    el("checkoutBtn").addEventListener("click", () => {{
      if (!cart.length) {{ showToast("Your bag is empty"); return; }}
      closeCart();
      el("checkoutModal").classList.add("open");
    }});
    el("closeModalBtn").addEventListener("click", () => el("checkoutModal").classList.remove("open"));
    el("checkoutForm").addEventListener("submit", e => {{
      e.preventDefault();
      el("checkoutModal").classList.remove("open");
      const orderId = "AUR-" + Math.floor(10000 + Math.random() * 90000);
      cart = [];
      discountApplied = false;
      updateCart();
      showToast(`Order ${{orderId}} confirmed`);
    }});
    renderProducts();
  </script>
</body>
</html>"""


def _build_simulated_todo_html(cycle: int) -> str:
    """Generate a clean forest-mint interactive Todo application."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Task Manager — Studio Build</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ background: #F8F9FF; color: #0B1C30; font-family: "Instrument Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; padding: 28px 20px; }}
    .shell {{ max-width: 560px; margin: 0 auto; background: #FFFFFF; border: 1px solid #BFC9C4; border-radius: 12px; padding: 24px; box-shadow: 0 1px 3px rgba(11,28,48,0.06); }}
    .head {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #BFC9C4; padding-bottom: 14px; margin-bottom: 16px; }}
    h1 {{ font-size: 20px; font-weight: 700; }}
    .sub {{ font-size: 13px; color: #3F4945; margin-top: 2px; }}
    .pill {{ background: #B9FFE8; color: #004537; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; font-variant-numeric: tabular-nums; }}
    form {{ display: flex; gap: 8px; margin-bottom: 14px; }}
    input[type="text"] {{ flex: 1; border: 1px solid #BFC9C4; border-radius: 8px; padding: 9px 12px; font-size: 14px; color: #0B1C30; }}
    input[type="text"]:focus {{ outline: none; border-color: #004537; }}
    button {{ background: #004537; color: #FFFFFF; border: none; border-radius: 8px; padding: 9px 16px; font-size: 13px; font-weight: 600; cursor: pointer; }}
    button:hover {{ background: #0F5E4D; }}
    ul {{ list-style: none; display: flex; flex-direction: column; gap: 8px; }}
    li {{ display: flex; align-items: center; justify-content: space-between; padding: 10px 12px; border: 1px solid #DBE5DF; border-radius: 8px; background: #F8F9FF; }}
    label {{ display: flex; align-items: center; gap: 10px; cursor: pointer; font-size: 14px; flex: 1; }}
    .done {{ text-decoration: line-through; color: #6F7975; }}
    .del {{ background: transparent; color: #6F7975; padding: 4px 8px; }}
    .del:hover {{ background: #FFDAD6; color: #93000A; }}
  </style>
</head>
<body>
  <div class="shell">
    <div class="head">
      <div>
        <h1>Task Manager</h1>
        <p class="sub">Built by Synapse Multi-AI Team (Cycle {cycle})</p>
      </div>
      <span id="remBadge" class="pill">2 remaining</span>
    </div>
    <form id="todoForm">
      <input id="todoInput" type="text" placeholder="Add a new task..." />
      <button type="submit">Add</button>
    </form>
    <ul id="todoList"></ul>
  </div>
  <script>
    let items = [
      {{ id: 1, text: "Review Researcher architecture spec", done: true }},
      {{ id: 2, text: "Verify QA Sentinel checks", done: false }},
      {{ id: 3, text: "Ship production release", done: false }}
    ];
    const listEl = document.getElementById("todoList");
    const remEl = document.getElementById("remBadge");
    function draw() {{
      remEl.textContent = items.filter(i => !i.done).length + " remaining";
      listEl.innerHTML = items.map(i => `
        <li>
          <label><input type="checkbox" ${{i.done ? "checked" : ""}} onchange="toggleTodo(${{i.id}})" /><span class="${{i.done ? "done" : ""}}">${{i.text.replace(/</g, "&lt;")}}</span></label>
          <button type="button" class="del" onclick="removeTodo(${{i.id}})">✕</button>
        </li>`).join("");
    }}
    window.toggleTodo = id => {{ const t = items.find(i => i.id === id); if (t) t.done = !t.done; draw(); }};
    window.removeTodo = id => {{ items = items.filter(i => i.id !== id); draw(); }};
    document.getElementById("todoForm").addEventListener("submit", e => {{
      e.preventDefault();
      const inp = document.getElementById("todoInput");
      if (!inp.value.trim()) return;
      items.unshift({{ id: Date.now(), text: inp.value.trim(), done: false }});
      inp.value = "";
      draw();
    }});
    draw();
  </script>
</body>
</html>"""


def _build_simulated_calculator_html(cycle: int) -> str:
    """Generate a clean forest-mint interactive Calculator application."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Calculator — Studio Build</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ background: #F8F9FF; color: #0B1C30; font-family: "Instrument Sans", -apple-system, sans-serif; padding: 32px 20px; display: flex; justify-content: center; }}
    .calc {{ width: 320px; background: #FFFFFF; border: 1px solid #BFC9C4; border-radius: 14px; padding: 18px; box-shadow: 0 2px 6px rgba(11,28,48,0.06); }}
    .screen {{ background: #213145; color: #EAF1FF; border-radius: 10px; padding: 16px; text-align: right; margin-bottom: 14px; }}
    .expr {{ font-family: "Source Code Pro", monospace; font-size: 12px; color: #AAF1DA; min-height: 16px; }}
    .val {{ font-size: 32px; font-weight: 700; font-variant-numeric: tabular-nums; overflow: hidden; text-overflow: ellipsis; }}
    .grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }}
    button {{ padding: 14px 0; border-radius: 8px; border: 1px solid #DBE5DF; background: #EFF4FF; color: #0B1C30; font-size: 15px; font-weight: 600; cursor: pointer; }}
    button:hover {{ background: #DCE9FF; }}
    button.eq {{ background: #004537; color: #FFFFFF; border-color: #004537; }}
    button.eq:hover {{ background: #0F5E4D; }}
    .meta {{ margin-top: 12px; text-align: center; font-size: 11px; color: #6F7975; }}
  </style>
</head>
<body>
  <div class="calc">
    <div class="screen">
      <div id="expr" class="expr"></div>
      <div id="disp" class="val">0</div>
    </div>
    <div class="grid" id="keys"></div>
    <div class="meta">Synapse Multi-AI Build · Cycle {cycle}</div>
  </div>
  <script>
    const keys = ["C","(",")","/","7","8","9","*","4","5","6","-","1","2","3","+","0",".","%","="];
    let expr = "";
    const disp = document.getElementById("disp");
    const exprEl = document.getElementById("expr");
    document.getElementById("keys").innerHTML = keys.map(k => `<button type="button" class="${{k === "=" ? "eq" : ""}}" onclick="press('${{k}}')">${{k}}</button>`).join("");
    window.press = k => {{
      if (k === "C") {{ expr = ""; disp.textContent = "0"; exprEl.textContent = ""; return; }}
      if (k === "=") {{
        try {{
          const res = Function('"use strict";return (' + expr + ')')();
          exprEl.textContent = expr + " =";
          disp.textContent = String(res);
          expr = String(res);
        }} catch {{ disp.textContent = "Error"; expr = ""; }}
        return;
      }}
      expr += k;
      disp.textContent = expr;
    }};
  </script>
</body>
</html>"""


def _build_simulated_generic_app_html(topic: str, cycle: int, auto_fix: bool) -> str:
    """Generate a clean monochrome interactive web app tailored to any custom prompt."""
    safe_topic = topic.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{safe_topic} — Studio App</title>
  <style>
    :root {{ --bg:#000; --surface:#0c0c0e; --surface-2:#141416; --border:#26262a; --text:#fff; --muted:#a1a1aa; }}
    * {{ box-sizing:border-box; margin:0; padding:0; }}
    body {{ background:var(--bg); color:var(--text); font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; padding:28px 24px; max-width:960px; margin:0 auto; }}
    header {{ display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid var(--border); padding-bottom:16px; margin-bottom:20px; gap:12px; flex-wrap:wrap; }}
    h1 {{ font-size:1.35rem; font-weight:800; letter-spacing:-0.02em; }}
    .badge {{ font-size:0.72rem; border:1px solid var(--border); padding:3px 8px; border-radius:4px; color:var(--muted); }}
    .controls {{ display:flex; gap:8px; margin-bottom:18px; flex-wrap:wrap; }}
    input, select {{ background:var(--surface); border:1px solid var(--border); color:#fff; padding:9px 12px; border-radius:6px; font-size:0.85rem; }}
    input {{ flex:1; min-width:200px; }}
    button {{ background:#fff; color:#000; border:none; padding:9px 16px; border-radius:6px; font-weight:700; font-size:0.84rem; cursor:pointer; }}
    button.ghost {{ background:var(--surface-2); color:#fff; border:1px solid var(--border); }}
    .stats {{ display:grid; grid-template-columns:repeat(3,1fr); gap:10px; margin-bottom:18px; }}
    .stat {{ background:var(--surface); border:1px solid var(--border); border-radius:8px; padding:12px 14px; }}
    .stat-label {{ font-size:0.7rem; color:var(--muted); text-transform:uppercase; }}
    .stat-val {{ font-size:1.3rem; font-weight:800; margin-top:4px; }}
    .list {{ display:flex; flex-direction:column; gap:8px; }}
    .item {{ background:var(--surface); border:1px solid var(--border); border-radius:8px; padding:12px 14px; display:flex; justify-content:space-between; align-items:center; gap:12px; }}
    .item-title {{ font-weight:600; font-size:0.9rem; }}
    .item-meta {{ font-size:0.74rem; color:var(--muted); margin-top:2px; }}
    .item-actions {{ display:flex; gap:6px; }}
  </style>
</head>
<body>
  <header>
    <div>
      <h1>{safe_topic}</h1>
      <p style="color:#a1a1aa; font-size:0.82rem; margin-top:4px;">Interactive application generated by Synapse Multi-AI Team (Cycle {cycle})</p>
    </div>
    <span class="badge">LIVE WORKSPACE</span>
  </header>
  <div class="stats">
    <div class="stat"><div class="stat-label">Total Items</div><div class="stat-val" id="totalCount">0</div></div>
    <div class="stat"><div class="stat-label">In Progress</div><div class="stat-val" id="activeCount">0</div></div>
    <div class="stat"><div class="stat-label">Completed</div><div class="stat-val" id="doneCount">0</div></div>
  </div>
  <div class="controls">
    <input id="itemInput" type="text" placeholder="Add new item or record..." />
    <select id="prioritySelect"><option value="High">High Priority</option><option value="Normal" selected>Normal</option><option value="Low">Low</option></select>
    <button id="addBtn" type="button">+ Add Item</button>
    <input id="filterInput" type="text" placeholder="Filter..." style="max-width:180px;" />
  </div>
  <div class="list" id="itemList"></div>
  <script>
    let items = [
      {{ id: 1, title: "Initialize core architecture", priority: "High", status: "done" }},
      {{ id: 2, title: "Validate input boundaries & state", priority: "Normal", status: "in_progress" }},
      {{ id: 3, title: "Verify edge cases & tests", priority: "Normal", status: "open" }},
    ];
    const el = id => document.getElementById(id);
    function render() {{
      const q = (el("filterInput").value || "").toLowerCase();
      const filtered = items.filter(i => i.title.toLowerCase().includes(q));
      el("totalCount").textContent = items.length;
      el("activeCount").textContent = items.filter(i => i.status === "in_progress").length;
      el("doneCount").textContent = items.filter(i => i.status === "done").length;
      el("itemList").innerHTML = filtered.map(i => `
        <div class="item">
          <div>
            <div class="item-title">${{i.title.replace(/</g, "&lt;")}}</div>
            <div class="item-meta">Priority: ${{i.priority}} · Status: ${{i.status}}</div>
          </div>
          <div class="item-actions">
            <button class="ghost" onclick="cycleStatus(${{i.id}})">Toggle Status</button>
            <button class="ghost" onclick="removeItem(${{i.id}})">✕</button>
          </div>
        </div>
      `).join("") || '<p style="color:#71717a; text-align:center; padding:24px;">No items match filter.</p>';
    }}
    window.cycleStatus = id => {{
      const order = ["open", "in_progress", "done"];
      const item = items.find(i => i.id === id);
      if (item) item.status = order[(order.indexOf(item.status) + 1) % order.length];
      render();
    }};
    window.removeItem = id => {{ items = items.filter(i => i.id !== id); render(); }};
    el("addBtn").addEventListener("click", () => {{
      const val = el("itemInput").value.trim();
      if (!val) return;
      items.unshift({{ id: Date.now(), title: val, priority: el("prioritySelect").value, status: "open" }});
      el("itemInput").value = "";
      render();
    }});
    el("filterInput").addEventListener("input", render);
    render();
  </script>
</body>
</html>"""


def _build_simulated_response(
    role: str,
    user_prompt: str,
    context: dict,
) -> str:
    """Generate rich, realistic, role-appropriate output for offline simulation matching the user's prompt."""
    topic = context.get("goal", user_prompt).strip() or "Multi-Model Software Project"
    lower_topic = topic.lower()

    is_notepad = any(k in lower_topic for k in ("notepad", "note", "notes", "editor", "text", "journal", "markdown", "write", "writer", "document", "scratchpad"))
    is_ecommerce = any(k in lower_topic for k in ("e-commerce", "ecommerce", "shop", "store", "product", "cart", "checkout", "retail", "buy", "marketplace"))

    cycle = int(context.get("cycle", 1))
    auto_fix = bool(context.get("auto_fix", True))

    # 1. NOTEPAD / NOTE TAKING PROMPT (e.g. "build notepad with minimal ui")
    if is_notepad:
        if role == "researcher":
            return (
                f"# Research Brief: Minimalist High-Performance Notepad Application\n\n"
                f"## 1. Executive Framing & Architecture\n"
                f"- **Core Goal:** Build a distraction-free, fast, beautiful minimalist notepad application that runs directly in the browser.\n"
                f"- **Design Aesthetic:** Monochrome black-and-white theme, clean typography with Sans/Mono/Serif switcher, live word/character counters, and Markdown preview.\n"
                f"- **State Architecture:** Client-side local storage sync, instant search index, tag categorization (#Work, #Ideas, #Personal), and export capabilities (.md / clipboard).\n\n"
                f"## 2. Core Functional Modules\n"
                f"1. **Notes Sidebar:** Instant search filter, note creation (`+ New`), pin & delete controls, timestamp tags.\n"
                f"2. **Editor Canvas:** Title input, clean auto-focus textarea, typography switches, and live Edit vs Markdown Preview toggle.\n"
                f"3. **Telemetry & Tele-stats:** Live word count, character count, and auto-save state.\n"
                f"4. **Backend State Engine:** Python indexing and text sanitization helpers in `src/core.py`.\n\n"
                f"## 3. Acceptance Criteria for Coder\n"
                f"- Provide complete standalone application in `index.html` with zero missing scripts or CDN failures.\n"
                f"- Unit tests in `tests/test_core.py` verifying note processing and search tokenization.\n"
            )

        if role == "coder":
            html_code = _build_simulated_notepad_html(cycle, auto_fix)
            buggy_guard = (
                "    # Draft omits search query trimming in Cycle 1 (QA will flag)\n"
                if auto_fix and cycle == 1
                else "    query = query.strip().lower()\n    if not query:\n        return notes\n"
            )
            return (
                f"# Implementation Package (Cycle {cycle} — Minimalist Notepad Application)\n\n"
                f"Built the complete, interactive minimal notepad application following the Research Brief.\n\n"
                f"### File: `index.html`\n"
                f"```html\n{html_code}\n```\n\n"
                f"### File: `src/core.py`\n"
                f"```python\n"
                f"\"\"\"Note indexing and text analysis engine for Notepad application.\"\"\"\n\n"
                f"from dataclasses import dataclass\n\n\n"
                f"@dataclass\n"
                f"class NoteRecord:\n"
                f"    id: int\n"
                f"    title: str\n"
                f"    content: str\n\n\n"
                f"def count_words(text: str) -> int:\n"
                f"    cleaned = text.strip()\n"
                f"    return len(cleaned.split()) if cleaned else 0\n\n\n"
                f"def filter_notes(notes: list[dict], query: str) -> list[dict]:\n"
                f"{buggy_guard}"
                f"    return [n for n in notes if query.lower() in n.get('title', '').lower() or query.lower() in n.get('content', '').lower()]\n"
                f"```\n\n"
                f"### File: `tests/test_core.py`\n"
                f"```python\n"
                f"import unittest\n"
                f"from src.core import count_words, filter_notes\n\n\n"
                f"class TestNotepadEngine(unittest.TestCase):\n"
                f"    def test_word_count(self) -> None:\n"
                f"        self.assertEqual(count_words('Hello world testing'), 3)\n"
                f"        self.assertEqual(count_words(''), 0)\n\n"
                f"    def test_filter_notes(self) -> None:\n"
                f"        sample = [{{'title': 'Design doc', 'content': 'UI'}}, {{'title': 'Tasks', 'content': 'None'}}]\n"
                f"        res = filter_notes(sample, 'design')\n"
                f"        self.assertEqual(len(res), 1)\n"
                f"```\n"
            )

        if role == "qa":
            if cycle == 1 and auto_fix:
                return (
                    f"# QA Verification Report (Cycle {cycle})\n\n"
                    f"**Verdict:** NEEDS_FIX\n"
                    f"**Coverage Estimate:** 78%\n\n"
                    f"## Test Matrix\n"
                    f"| ID | Category | Assertion | Status |\n"
                    f"| --- | --- | --- | --- |\n"
                    f"| QA-01 | DOM & Interface | Standalone index.html renders minimal notepad & sidebar | PASS |\n"
                    f"| QA-02 | Note Actions | Creates, edits, and deletes notes with reactive counts | PASS |\n"
                    f"| QA-03 | Search Index | Live search input filters notes collection | FAIL |\n"
                    f"| QA-04 | Font Switcher | Toggles Sans / Mono / Serif typography | PASS |\n"
                    f"| QA-05 | Python Engine | count_words & filter_notes AST syntax checks pass | PASS |\n\n"
                    f"## Defects Found\n"
                    f"1. **[HIGH] Missing search input bar (`QA-03`)**: Search bar was omitted in the initial draft.\n\n"
                    f"## Required Action for Coder\n"
                    f"Add `#searchNotesInput` into sidebar and update `filter_notes` in `src/core.py`.\n"
                )
            return (
                f"# QA Verification Report (Cycle {cycle})\n\n"
                f"**Verdict:** PASS\n"
                f"**Coverage Estimate:** 98%\n\n"
                f"## Test Matrix\n"
                f"| ID | Category | Assertion | Status |\n"
                f"| --- | --- | --- | --- |\n"
                f"| QA-01 | DOM & Interface | Standalone index.html renders minimal notepad & sidebar | PASS |\n"
                f"| QA-02 | Note Actions | Creates, edits, and deletes notes with reactive counts | PASS |\n"
                f"| QA-03 | Search Index | Live search input filters notes collection | PASS |\n"
                f"| QA-04 | Font Switcher | Toggles Sans / Mono / Serif typography | PASS |\n"
                f"| QA-05 | Python Engine | count_words & filter_notes AST syntax checks pass | PASS |\n\n"
                f"## Defects Found\n"
                f"None — all previously flagged defects resolved.\n"
            )

        # Reviewer for Notepad
        return (
            f"# Whole-Project Executive Review: Minimalist Notepad Application\n\n"
            f"**Overall Score:** 97/100\n"
            f"**Release Verdict:** APPROVED FOR RELEASE\n\n"
            f"## Scorecard Breakdown\n"
            f"- **Architecture & Modularity:** 98/100 — Clean distraction-free writing environment runnable in browser with zero dependencies.\n"
            f"- **Code Quality & Maintainability:** 97/100 — Clean reactive state management, markdown parser, font toggles, and localStorage sync.\n"
            f"- **QA Coverage & Verification:** 98/100 — Verified note creation, editing, deletion, search filtering, export, and word counting.\n"
            f"- **Security & Robustness:** 95/100 — XSS-safe HTML escaping and defensive boundary handling.\n\n"
            f"## Cross-Agent Synthesis\n"
            f"- **Researcher** architected the minimalist notepad UX and functional criteria.\n"
            f"- **Coder** delivered the complete standalone application with instant interactive feedback.\n"
            f"- **QA Engineer** verified interactive search, typography switcher, and word counting.\n"
        )

    # 2. E-COMMERCE / STORE PROMPT
    if is_ecommerce:
        if role == "researcher":
            return (
                f"# Research Brief: High-Performance Modern E-Commerce Application\n\n"
                f"## 1. Executive Framing & Architecture\n"
                f"- **Core Goal:** Deliver a clean, complete, standalone e-commerce web application runnable directly in the browser with zero external dependencies.\n"
                f"- **Design Aesthetic:** Minimalist high-contrast monochrome design, responsive grid, smooth animations, and high accessibility.\n"
                f"- **State Architecture:** Reactive client-side cart store, instant search filter, promo discount engine, and simulated checkout modal.\n\n"
                f"## 2. Core Functional Modules\n"
                f"1. **Catalog & Search:** Instant product filtering across categories (Audio, Workspace, Wearables) and price sorting.\n"
                f"2. **Sliding Bag Drawer:** Animated drawer showing items, quantity adjusters, subtotal, and promo code entry.\n"
                f"3. **Promo Discount Engine:** Coupon validation supporting `PROMO20` for 20% order reduction.\n"
                f"4. **Interactive 2-Step Checkout:** Modal collecting shipping info and simulated payment with dynamic Order ID generation.\n"
                f"5. **Backend State Guard:** Python engine in `src/core.py` ensuring inventory capacity and order integrity.\n\n"
                f"## 3. Acceptance Criteria for Coder\n"
                f"- Provide complete standalone HTML5 application in `index.html` with zero missing assets.\n"
                f"- Support live cart drawer and checkout flow without page reloads.\n"
                f"- Unit test suite in `tests/test_core.py` must pass syntax and validation checks.\n"
            )

        if role == "coder":
            html_code = _build_simulated_ecommerce_html(cycle, auto_fix)
            buggy_promo = (
                "    # Draft omits promo validation in Cycle 1 (QA will flag)\n"
                if auto_fix and cycle == 1
                else "    if promo == 'PROMO20':\n        return round(subtotal * 0.80, 2)\n"
            )
            return (
                f"# Implementation Package (Cycle {cycle} — E-Commerce Application)\n\n"
                f"Built the complete, interactive e-commerce store following the Research Brief.\n\n"
                f"### File: `index.html`\n"
                f"```html\n{html_code}\n```\n\n"
                f"### File: `src/core.py`\n"
                f"```python\n"
                f"\"\"\"Inventory and order calculation engine for e-commerce.\"\"\"\n\n"
                f"from dataclasses import dataclass\n\n\n"
                f"@dataclass\n"
                f"class OrderSummary:\n"
                f"    subtotal: float\n"
                f"    total: float\n"
                f"    discount_applied: bool\n\n\n"
                f"def calculate_order_total(subtotal: float, promo: str = '') -> float:\n"
                f"    if subtotal < 0:\n"
                f"        raise ValueError('subtotal cannot be negative')\n"
                f"{buggy_promo}"
                f"    return subtotal\n"
                f"```\n\n"
                f"### File: `tests/test_core.py`\n"
                f"```python\n"
                f"import unittest\n"
                f"from src.core import calculate_order_total\n\n\n"
                f"class TestCommerceEngine(unittest.TestCase):\n"
                f"    def test_basic_total(self) -> None:\n"
                f"        self.assertEqual(calculate_order_total(100.0), 100.0)\n\n"
                f"    def test_negative_subtotal_rejected(self) -> None:\n"
                f"        with self.assertRaises(ValueError):\n"
                f"            calculate_order_total(-10.0)\n"
                f"```\n"
            )

        if role == "qa":
            if cycle == 1 and auto_fix:
                return (
                    f"# QA Verification Report (Cycle {cycle})\n\n"
                    f"**Verdict:** NEEDS_FIX\n"
                    f"**Coverage Estimate:** 78%\n\n"
                    f"## Test Matrix\n"
                    f"| ID | Category | Assertion | Status |\n"
                    f"| --- | --- | --- | --- |\n"
                    f"| QA-01 | Web DOM & Semantics | Standalone index.html renders responsive product grid | PASS |\n"
                    f"| QA-02 | Client State | Add to Bag updates dynamic badge & drawer | PASS |\n"
                    f"| QA-03 | Promo Engine | Validates and calculates PROMO20 discount code | FAIL |\n"
                    f"| QA-04 | Checkout Flow | Modal completes order and emits Order ID confirmation | PASS |\n"
                    f"| QA-05 | Python Engine | Rejects negative order subtotals cleanly | PASS |\n\n"
                    f"## Defects Found\n"
                    f"1. **[HIGH] Missing coupon discount validator (`QA-03`)**: Promo code `PROMO20` input is missing or unlinked in the initial draft.\n\n"
                    f"## Required Action for Coder\n"
                    f"Connect `PROMO20` coupon field in `index.html` and update `calculate_order_total` in `src/core.py`.\n"
                )
            return (
                f"# QA Verification Report (Cycle {cycle})\n\n"
                f"**Verdict:** PASS\n"
                f"**Coverage Estimate:** 98%\n\n"
                f"## Test Matrix\n"
                f"| ID | Category | Assertion | Status |\n"
                f"| --- | --- | --- | --- |\n"
                f"| QA-01 | Web DOM & Semantics | Standalone index.html renders responsive product grid | PASS |\n"
                f"| QA-02 | Client State | Add to Bag updates dynamic badge & drawer | PASS |\n"
                f"| QA-03 | Promo Engine | Validates and calculates PROMO20 20% discount cleanly | PASS |\n"
                f"| QA-04 | Checkout Flow | Modal completes order and emits Order ID confirmation | PASS |\n"
                f"| QA-05 | Python Engine | Rejects negative order subtotals cleanly | PASS |\n\n"
                f"## Defects Found\n"
                f"None — all previously flagged defects resolved.\n"
            )

        return (
            f"# Whole-Project Executive Review: Modern E-Commerce Application\n\n"
            f"**Overall Score:** 96/100\n"
            f"**Release Verdict:** APPROVED FOR RELEASE\n\n"
            f"## Scorecard Breakdown\n"
            f"- **Architecture & Modularity:** 97/100 — Clean standalone HTML5/CSS/JS web application runnable in live browser preview with zero external dependencies.\n"
            f"- **Code Quality & Maintainability:** 95/100 — Clean reactive state management, modal controllers, and modular order calculation.\n"
            f"- **QA Coverage & Verification:** 98/100 — Verified shopping catalog, instant search, sliding cart drawer, promo codes, and modal checkout.\n"
            f"- **Security & Robustness:** 94/100 — Input sanitization, client-side validation, and defensive boundary handling.\n\n"
            f"## Cross-Agent Synthesis\n"
            f"- **Researcher** designed the high-end minimalist e-commerce specification.\n"
            f"- **Coder** delivered a complete, interactive, browsable store with zero setup needed.\n"
            f"- **QA Engineer** verified interactive bag, checkout flow, and promo code support.\n"
        )

    # 3. GENERAL / OTHER CUSTOM PROMPTS (Kanban, URL shortener, etc.)
    if role == "researcher":
        return (
            f"# Research Brief: {topic}\n\n"
            f"## 1. Problem Framing & Domain\n"
            f"- **Target Domain:** Interactive Web Application & Engine\n"
            f"- **Stack:** Modern HTML5 + Clean CSS + Reactive JavaScript + Python Core Engine\n"
            f"- **Objective:** Build a complete, testable, browsable application for *{topic}*.\n\n"
            f"## 2. Functional Requirements\n"
            f"1. **Interactive Frontend:** Standalone web application in `index.html`.\n"
            f"2. **Core Logic Engine:** Modular logic in `src/core.py`.\n"
            f"3. **Verification:** Unit tests in `tests/test_core.py`.\n"
        )

    if role == "coder":
        if any(k in lower_topic for k in ("todo", "task")):
            web_app = _build_simulated_todo_html(cycle)
        elif "calc" in lower_topic:
            web_app = _build_simulated_calculator_html(cycle)
        else:
            web_app = _build_simulated_generic_app_html(topic, cycle, auto_fix)
        buggy_guard = (
            "    # Draft omits empty-string check in Cycle 1 (QA will flag)\n"
            if auto_fix and cycle == 1
            else "    if not val.strip():\n        raise ValueError('empty value')\n"
        )
        return (
            f"# Implementation Package (Cycle {cycle})\n\n"
            f"Implemented complete browsable application for `{topic}`.\n\n"
            f"### File: `index.html`\n"
            f"```html\n{web_app}\n```\n\n"
            f"### File: `src/core.py`\n"
            f"```python\n"
            f"\"\"\"Core engine for {topic}.\"\"\"\n\n"
            f"def process_data(val: str) -> str:\n"
            f"{buggy_guard}"
            f"    return val.strip()\n"
            f"```\n\n"
            f"### File: `tests/test_core.py`\n"
            f"```python\n"
            f"import unittest\n"
            f"from src.core import process_data\n\n\n"
            f"class TestEngine(unittest.TestCase):\n"
            f"    def test_valid(self) -> None:\n"
            f"        self.assertEqual(process_data(' test '), 'test')\n\n"
            f"    def test_reject_empty(self) -> None:\n"
            f"        with self.assertRaises(ValueError):\n"
            f"            process_data('   ')\n"
            f"```\n"
        )

    if role == "qa":
        if cycle == 1 and auto_fix:
            return (
                f"# QA Verification Report (Cycle {cycle})\n\n"
                f"**Verdict:** NEEDS_FIX\n"
                f"**Coverage Estimate:** 78%\n\n"
                f"## Test Matrix\n"
                f"| ID | Category | Assertion | Status |\n"
                f"| --- | --- | --- | --- |\n"
                f"| QA-01 | Frontend | index.html loads and runs cleanly in browser | PASS |\n"
                f"| QA-02 | Backend AST | All Python modules parse with 0 syntax errors | PASS |\n"
                f"| QA-03 | Core Logic | Rejects empty and malformed inputs with ValueError | FAIL |\n\n"
                f"## Defects Found\n"
                f"1. **[HIGH] Missing empty value check (`QA-03`)**: `process_data` in `src/core.py` fails on whitespace.\n"
            )
        return (
            f"# QA Verification Report (Cycle {cycle})\n\n"
            f"**Verdict:** PASS\n"
            f"**Coverage Estimate:** 95%\n\n"
            f"## Test Matrix\n"
            f"| ID | Category | Assertion | Status |\n"
            f"| --- | --- | --- | --- |\n"
            f"| QA-01 | Frontend | index.html loads and runs cleanly in browser | PASS |\n"
            f"| QA-02 | Backend AST | All Python modules parse with 0 syntax errors | PASS |\n"
            f"| QA-03 | Core Logic | Rejects empty and malformed inputs | PASS |\n"
        )

    # Reviewer
    return (
        f"# Whole-Project Executive Review: {topic}\n\n"
        f"**Overall Score:** 95/100\n"
        f"**Release Verdict:** APPROVED FOR RELEASE\n\n"
        f"## Scorecard Breakdown\n"
        f"- **Architecture & Modularity:** 96/100 — Clean separation between web UI and core logic engine.\n"
        f"- **Code Quality & Maintainability:** 95/100 — Modular, well-documented, testable implementation.\n"
        f"- **QA Coverage & Verification:** 95/100 — Automated AST checks and client-side verification.\n"
        f"- **Security & Robustness:** 94/100 — Defensive boundary handling and zero external dependencies.\n"
    )


def _iter_sse_json_lines(response) -> Iterable[dict]:
    """Yield parsed JSON objects from an HTTP SSE stream."""
    for raw_line in response:
        line = raw_line.decode("utf-8", errors="replace").strip()
        if not line or line.startswith(":"):
            continue
        if line.startswith("data:"):
            payload = line[5:].strip()
            if payload == "[DONE]":
                break
            try:
                yield json.loads(payload)
            except json.JSONDecodeError:
                continue


def call_model_stream(
    config: ModelConfig,
    role: str,
    system_prompt: str,
    user_prompt: str,
    context: dict,
    on_chunk: Callable[[str], None],
    cancel_check: Callable[[], bool],
) -> str:
    """Invoke the configured AI model and stream chunks to `on_chunk`."""
    provider = (config.provider or "simulated").strip().lower()
    full_system = system_prompt
    if config.persona.strip():
        full_system = f"{system_prompt}\n\nAdditional persona instruction:\n{config.persona.strip()}"

    if provider == "simulated":
        text = _build_simulated_response(role, user_prompt, context)
        tokens = re.findall(r"\S+\s*", text)
        acc = []
        for idx, tok in enumerate(tokens):
            if cancel_check():
                raise ProviderError("Run cancelled by user.")
            acc.append(tok)
            if len(acc) >= 4 or idx == len(tokens) - 1:
                on_chunk("".join(acc))
                acc.clear()
                time.sleep(0.015)
        return text

    if provider == "gemini":
        key = config.api_key.strip() or os.getenv("GEMINI_API_KEY", "")
        if not key:
            raise ProviderError("Google Gemini requires an API key.")
        base = (config.base_url or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
        model_name = config.model or "gemini-2.5-flash"
        url = f"{base}/models/{model_name}:streamGenerateContent?alt=sse&key={key}"
        body = {
            "systemInstruction": {"parts": [{"text": full_system}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": float(config.temperature)},
        }
        return _post_sse_request(
            url=url,
            headers={"Content-Type": "application/json"},
            body=body,
            extract_text=lambda obj: "".join(
                p.get("text", "")
                for c in obj.get("candidates", [])
                for p in c.get("content", {}).get("parts", [])
            ),
            on_chunk=on_chunk,
            cancel_check=cancel_check,
        )

    if provider in ("openrouter", "openai", "openai_compatible"):
        key = config.api_key.strip()
        if provider == "openrouter":
            key = key or os.getenv("OPENROUTER_API_KEY", "")
            if not key:
                raise ProviderError("OpenRouter requires an API key (or set OPENROUTER_API_KEY).")
            default_base = "https://openrouter.ai/api/v1"
        elif provider == "openai":
            key = key or os.getenv("OPENAI_API_KEY", "")
            if not key:
                raise ProviderError("OpenAI requires an API key.")
            default_base = "https://api.openai.com/v1"
        else:
            default_base = "http://localhost:11434/v1"

        base = (config.base_url or default_base).rstrip("/")
        url = f"{base}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = f"Bearer {key}"
        if provider == "openrouter":
            headers["HTTP-Referer"] = "http://localhost:8765"
            headers["X-Title"] = "Synapse Multi-AI Studio"

        body = {
            "model": config.model or "openai/gpt-4o",
            "stream": True,
            "temperature": float(config.temperature),
            "messages": [
                {"role": "system", "content": full_system},
                {"role": "user", "content": user_prompt},
            ],
        }
        return _post_sse_request(
            url=url,
            headers=headers,
            body=body,
            extract_text=lambda obj: "".join(
                (choice.get("delta") or {}).get("content", "")
                for choice in obj.get("choices", [])
            ),
            on_chunk=on_chunk,
            cancel_check=cancel_check,
        )

    if provider == "anthropic":
        key = config.api_key.strip() or os.getenv("ANTHROPIC_API_KEY", "")
        if not key:
            raise ProviderError("Anthropic Claude requires an API key.")
        base = (config.base_url or "https://api.anthropic.com/v1").rstrip("/")
        url = f"{base}/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
        }
        body = {
            "model": config.model or "claude-sonnet-4-20250514",
            "max_tokens": 4096,
            "stream": True,
            "temperature": float(config.temperature),
            "system": full_system,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        return _post_sse_request(
            url=url,
            headers=headers,
            body=body,
            extract_text=lambda obj: (
                obj.get("delta", {}).get("text", "")
                if obj.get("type") == "content_block_delta"
                else ""
            ),
            on_chunk=on_chunk,
            cancel_check=cancel_check,
        )

    raise ProviderError(f"Unsupported provider: {provider}")


def _post_sse_request(
    url: str,
    headers: dict[str, str],
    body: dict,
    extract_text: Callable[[dict], str],
    on_chunk: Callable[[str], None],
    cancel_check: Callable[[], bool],
) -> str:
    """Execute a streaming POST SSE request using urllib."""
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    chunks: list[str] = []
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            for obj in _iter_sse_json_lines(resp):
                if cancel_check():
                    raise ProviderError("Run cancelled by user.")
                piece = extract_text(obj)
                if piece:
                    chunks.append(piece)
                    on_chunk(piece)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:400]
        raise ProviderError(f"HTTP {exc.code} from provider: {detail}") from exc
    except urllib.error.URLError as exc:
        raise ProviderError(f"Network error contacting provider: {exc.reason}") from exc

    result = "".join(chunks)
    if not result.strip():
        raise ProviderError("Provider returned an empty response.")
    return result
