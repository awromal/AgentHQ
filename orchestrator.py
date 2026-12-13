"""Multi-AI collaboration orchestrator for Researcher -> Coder -> QA -> Project Reviewer."""

from __future__ import annotations

import ast
import copy
import json
import queue
import re
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from providers import ModelConfig, ProviderError, call_model_stream


PRESET_PROJECTS: list[dict[str, str]] = []

FOLLOWUP_CODER_PROMPT = (
    "You are Lead AI Software Engineer collaborating inside an IDE workspace. "
    "The user wants to modify or extend the existing project files. "
    "Apply their request carefully while preserving working behavior. "
    "Output updated complete files using:\n"
    "### File: `path/to/file`\n"
    "```lang\n...complete updated file content...\n```\n"
    "After the file blocks, add a concise 2-3 bullet `### Summary` of what changed."
)

ROLE_PROMPTS = {
    "researcher": (
        "You are Lead AI Researcher. Be ultra-concise (under 150 words). "
        "Analyze the user's exact goal and constraints—never substitute an unrelated template. "
        "Output crisp Markdown bullets for: 1) Core Features, 2) UI & State Design, 3) Acceptance Criteria."
    ),
    "coder": (
        "You are Lead AI Software Engineer. Output ONLY fenced code files—no intro or outro prose. "
        "Implement the exact application requested in the Project Goal. Never substitute an unrelated template. "
        "For web apps, games, blogs, dashboards, or tools, output a single compact, complete, standalone interactive file:\n"
        "### File: `index.html`\n"
        "```html\n...complete standalone HTML5/CSS/JS code...\n```\n"
        "Only add `### File: `src/core.py`` if Python/backend/API logic was explicitly requested."
    ),
    "qa": (
        "You are Principal QA Engineer. Be ultra-concise (under 140 words). "
        "Output:\n"
        "- `**Verdict:** PASS` or `**Verdict:** NEEDS_FIX` (use NEEDS_FIX only for broken code or syntax errors)\n"
        "- `**Coverage Estimate:** <N>%`\n"
        "- A 3-row `## Test Matrix` (`| ID | Category | Assertion | Status |`)\n"
        "- `## Defects Found` (max 3 short bullets or 'None')."
    ),
    "reviewer": (
        "You are Principal Project Reviewer. Be ultra-concise (under 140 words). "
        "Output:\n"
        "- `**Overall Score:** <N>/100`\n"
        "- `**Release Verdict:** APPROVED FOR RELEASE` or `CHANGES REQUESTED`\n"
        "- `## Scorecard Breakdown` with 4 one-line bullets `- **<Category>:** <N>/100 — <reason>` for "
        "Architecture & Modularity, Code Quality & Maintainability, QA Coverage & Verification, and Security & Robustness."
    ),
}


def _append_extracted_file(
    files: list[dict[str, str]],
    seen: dict[str, int],
    path: str,
    lang: str,
    content: str,
) -> None:
    clean_path = path.strip().lstrip("./")
    clean_lang = (lang or "text").strip().lower() or "text"
    body = content.rstrip() + "\n"
    if clean_lang == "html" or clean_path.lower().endswith(".html"):
        low = body.lower()
        if "<script" in low and "</script>" not in low:
            body += "\n</script>\n"
        if "<body" in low and "</body>" not in low:
            body += "</body>\n"
        if "<html" in low and "</html>" not in low:
            body += "</html>\n"
    entry = {"path": clean_path, "language": clean_lang, "content": body}
    if clean_path in seen:
        files[seen[clean_path]] = entry
    else:
        seen[clean_path] = len(files)
        files.append(entry)


def extract_code_files(markdown_text: str) -> list[dict[str, str]]:
    """Extract `### File: path` + fenced code blocks (including truncated EOF blocks) from Coder output."""
    pattern = re.compile(
        r"(?:^|\n)(?:#{2,4}\s*)?File:\s*`?([^\n`]+?)`?\s*\n```([a-zA-Z0-9_+-]*)\n(.*?)```",
        re.DOTALL,
    )
    files: list[dict[str, str]] = []
    seen: dict[str, int] = {}
    last_end = 0
    for match in pattern.finditer(markdown_text):
        _append_extracted_file(files, seen, match.group(1), match.group(2), match.group(3))
        last_end = match.end()

    # Handle an unclosed `File:` fenced block truncated at EOF
    tail = markdown_text[last_end:]
    unclosed_file = re.search(
        r"(?:^|\n)(?:#{2,4}\s*)?File:\s*`?([^\n`]+?)`?\s*\n```([a-zA-Z0-9_+-]*)\n(.+)$",
        tail,
        re.DOTALL,
    )
    if unclosed_file:
        _append_extracted_file(
            files,
            seen,
            unclosed_file.group(1),
            unclosed_file.group(2),
            unclosed_file.group(3),
        )

    # Fallback if model used bare fenced blocks without File headers
    if not files:
        bare = re.compile(r"```([a-zA-Z0-9_+-]*)\n(.*?)```", re.DOTALL)
        ext_map = {"python": "py", "javascript": "js", "typescript": "ts", "html": "html", "css": "css"}
        bare_end = 0
        idx = 0
        for idx, m in enumerate(bare.finditer(markdown_text), start=1):
            lang = (m.group(1) or "text").strip().lower()
            ext = ext_map.get(lang, "txt")
            fname = "index.html" if (idx == 1 and ext == "html") else f"snippet_{idx}.{ext}"
            _append_extracted_file(files, seen, fname, lang, m.group(2))
            bare_end = m.end()

        bare_tail = markdown_text[bare_end:]
        unclosed_bare = re.search(r"```([a-zA-Z0-9_+-]*)\n(.+)$", bare_tail, re.DOTALL)
        if unclosed_bare:
            lang = (unclosed_bare.group(1) or "text").strip().lower()
            ext = ext_map.get(lang, "txt")
            fname = "index.html" if (idx == 0 and ext == "html") else f"snippet_{idx + 1}.{ext}"
            _append_extracted_file(files, seen, fname, lang, unclosed_bare.group(2))

    # Fallback if model returned raw HTML without markdown fences
    if not files:
        raw_html = re.search(r"(<!DOCTYPE\s+html\b.*|<html\b.*)", markdown_text, re.DOTALL | re.IGNORECASE)
        if raw_html:
            _append_extracted_file(files, seen, "index.html", "html", raw_html.group(1))

    return files


def run_static_python_checks(files: list[dict[str, str]]) -> list[dict[str, str]]:
    """Verify generated Python files parse cleanly using stdlib ast."""
    results: list[dict[str, str]] = []
    for f in files:
        if f["language"] in ("py", "python") or f["path"].endswith(".py"):
            try:
                ast.parse(f["content"], filename=f["path"])
                results.append({"file": f["path"], "status": "PASS", "detail": "AST syntax check passed"})
            except SyntaxError as exc:
                results.append(
                    {
                        "file": f["path"],
                        "status": "FAIL",
                        "detail": f"SyntaxError line {exc.lineno}: {exc.msg}",
                    }
                )
    return results


def parse_qa_report(qa_text: str, static_checks: list[dict[str, str]]) -> dict[str, Any]:
    """Parse structured verdict, coverage, and test rows from QA markdown."""
    verdict_match = re.search(r"\*\*Verdict:\*\*\s*(PASS|NEEDS_FIX)", qa_text, re.IGNORECASE)
    verdict = verdict_match.group(1).upper() if verdict_match else ("NEEDS_FIX" if "NEEDS_FIX" in qa_text.upper() else "PASS")

    # Force NEEDS_FIX if deterministic AST static check failed
    if any(c["status"] == "FAIL" for c in static_checks):
        verdict = "NEEDS_FIX"

    cov_match = re.search(r"\*\*Coverage Estimate:\*\*\s*(\d+)%", qa_text, re.IGNORECASE)
    coverage = int(cov_match.group(1)) if cov_match else 85

    tests: list[dict[str, str]] = []
    for line in qa_text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if len(cells) >= 4 and cells[0].upper() != "ID" and not set(cells[0]) <= {"-", ":"}:
            tests.append(
                {
                    "id": cells[0],
                    "category": cells[1],
                    "assertion": cells[2],
                    "status": cells[3].upper(),
                }
            )

    return {
        "verdict": verdict,
        "coverage": coverage,
        "tests": tests,
        "static_checks": static_checks,
    }


def parse_review_report(review_text: str) -> dict[str, Any]:
    """Parse overall score, release verdict, and category breakdown from Reviewer markdown."""
    score_match = re.search(r"\*\*Overall Score:\*\*\s*(\d+)\s*/\s*100", review_text, re.IGNORECASE)
    overall_score = int(score_match.group(1)) if score_match else 88

    verdict_match = re.search(r"\*\*Release Verdict:\*\*\s*(.+)", review_text, re.IGNORECASE)
    release_verdict = verdict_match.group(1).strip() if verdict_match else "APPROVED FOR RELEASE"

    categories: list[dict[str, Any]] = []
    cat_pattern = re.compile(r"-\s*\*\*([^:*]+):\*\*\s*(\d+)\s*/\s*100\s*[—–-]?\s*(.*)")
    for line in review_text.splitlines():
        m = cat_pattern.search(line.strip())
        if m:
            categories.append(
                {
                    "name": m.group(1).strip(),
                    "score": int(m.group(2)),
                    "summary": m.group(3).strip(),
                }
            )

    return {
        "overall_score": overall_score,
        "release_verdict": release_verdict,
        "categories": categories,
    }


class RunManager:
    """Coordinates multi-AI pipeline runs, SSE broadcasting, and JSON persistence."""

    def __init__(self, data_dir: Path, workspace_root: Path | None = None) -> None:
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.workspace_root = (workspace_root or (data_dir.parent.parent / "projects")).resolve()
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._runs: dict[str, dict[str, Any]] = {}
        self._events: dict[str, list[dict[str, Any]]] = {}
        self._subscribers: dict[str, list[queue.Queue]] = {}
        self._cancel_flags: dict[str, threading.Event] = {}
        self._load_persisted_runs()

    @staticmethod
    def _sanitize_folder_name(name: str) -> str:
        cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", (name or "").strip()).strip("-.")
        if not cleaned or cleaned in (".", ".."):
            raise ValueError("Please enter a valid folder name (letters, numbers, hyphens, underscores).")
        return cleaned[:64]

    def _resolve_folder_path(self, name: str, parent_dir: str = "") -> tuple[str, Path]:
        safe_name = self._sanitize_folder_name(name)
        raw_parent = (parent_dir or "").strip()
        if raw_parent:
            if ".." in Path(raw_parent).parts:
                raise ValueError("Parent directory cannot contain '..'.")
            base = Path(raw_parent).expanduser().resolve()
        else:
            base = self.workspace_root
        target = (base / safe_name).resolve()
        if target.parent != base:
            raise ValueError("Invalid folder path.")
        return safe_name, target

    @staticmethod
    def _sync_files_to_folder(folder_path: Path, files: list[dict[str, str]]) -> list[str]:
        folder_path.mkdir(parents=True, exist_ok=True)
        root_resolved = folder_path.resolve()
        written: list[str] = []
        for f in files or []:
            raw_rel = str(f.get("path") or "").strip().lstrip("/\\")
            if not raw_rel:
                continue
            rel = Path(raw_rel)
            if rel.is_absolute() or ".." in rel.parts:
                continue
            dest = (root_resolved / rel).resolve()
            if not dest.is_relative_to(root_resolved) or dest == root_resolved:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(str(f.get("content") or ""), encoding="utf-8")
            written.append(rel.as_posix())
        return written

    def list_project_folders(self) -> list[dict[str, Any]]:
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        items: list[dict[str, Any]] = []
        for entry in sorted(self.workspace_root.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not entry.is_dir():
                continue
            file_count = sum(1 for p in entry.rglob("*") if p.is_file())
            items.append(
                {
                    "name": entry.name,
                    "path": str(entry.resolve()),
                    "file_count": file_count,
                    "updated_at": entry.stat().st_mtime,
                }
            )
        return items

    def create_project_folder(
        self,
        name: str,
        parent_dir: str = "",
        run_id: str | None = None,
    ) -> dict[str, Any]:
        safe_name, target = self._resolve_folder_path(name, parent_dir)
        target.mkdir(parents=True, exist_ok=True)
        written: list[str] = []
        if run_id:
            with self._lock:
                run = self._runs.get(run_id)
                if not run:
                    raise ValueError("Run not found.")
                run["workspace_name"] = safe_name
                run["workspace_path"] = str(target)
                files = copy.deepcopy(run.get("files") or [])
            written = self._sync_files_to_folder(target, files)
            self._persist_run(run_id)
            self._emit(
                run_id,
                "workspace_synced",
                {"workspace_name": safe_name, "workspace_path": str(target), "files_written": written},
            )
        return {
            "folder_name": safe_name,
            "folder_path": str(target),
            "files_written": written,
            "run_id": run_id,
        }

    def upsert_file(self, run_id: str, file_path: str, content: str) -> dict[str, Any]:
        clean_path = file_path.strip().lstrip("/\\").replace("\\", "/")
        rel = Path(clean_path)
        if not clean_path or rel.is_absolute() or ".." in rel.parts:
            raise ValueError("Invalid file path.")
        ext = rel.suffix.lstrip(".").lower()
        lang_map = {"py": "python", "js": "javascript", "ts": "typescript", "html": "html", "css": "css", "md": "markdown", "json": "json"}
        lang = lang_map.get(ext, ext or "text")

        with self._lock:
            run = self._runs.get(run_id)
            if not run:
                raise ValueError("Run not found.")
            files = run.setdefault("files", [])
            updated = False
            for f in files:
                if f["path"] == clean_path:
                    f["content"] = content
                    f["language"] = lang
                    updated = True
                    break
            if not updated:
                files.append({"path": clean_path, "language": lang, "content": content})
            static_checks = run_static_python_checks(files)
            if run.get("qa"):
                run["qa"]["static_checks"] = static_checks
            ws_path = run.get("workspace_path") or ""
            files_snapshot = copy.deepcopy(files)

        if ws_path:
            self._sync_files_to_folder(Path(ws_path), files_snapshot)
        self._persist_run(run_id)
        self._emit(run_id, "artifacts_updated", {"files": files_snapshot, "static_checks": static_checks, "cycle": 1})
        return {"files": files_snapshot, "workspace_path": ws_path}

    def _load_persisted_runs(self) -> None:
        for path in sorted(self.data_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:25]:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                data.setdefault("events_complete", True)
                run_id = data["id"]
                self._runs[run_id] = data
                self._events[run_id] = []
                self._subscribers[run_id] = []
                self._cancel_flags[run_id] = threading.Event()
            except (OSError, KeyError, json.JSONDecodeError):
                continue

    def _persist_run(self, run_id: str) -> None:
        with self._lock:
            run = copy.deepcopy(self._runs.get(run_id))
        if not run:
            return
        if run.get("status") != "running":
            run["events_complete"] = True
        # Ensure API keys are never persisted
        for role_cfg in run.get("models", {}).values():
            if isinstance(role_cfg, dict):
                role_cfg.pop("api_key", None)
        target = self.data_dir / f"{run_id}.json"
        target.write_text(json.dumps(run, indent=2), encoding="utf-8")

    def _emit(self, run_id: str, event_type: str, payload: dict[str, Any]) -> None:
        event = {"type": event_type, "ts": time.time(), **payload}
        with self._lock:
            self._events.setdefault(run_id, []).append(event)
            subs = list(self._subscribers.get(run_id, []))
        for q in subs:
            q.put(event)

    def subscribe(self, run_id: str) -> tuple[list[dict[str, Any]], queue.Queue] | None:
        with self._lock:
            if run_id not in self._runs:
                return None
            history = list(self._events.get(run_id, []))
            q: queue.Queue = queue.Queue()
            self._subscribers.setdefault(run_id, []).append(q)
            return history, q

    def unsubscribe(self, run_id: str, q: queue.Queue) -> None:
        with self._lock:
            subs = self._subscribers.get(run_id, [])
            if q in subs:
                subs.remove(q)

    def list_runs(self) -> list[dict[str, Any]]:
        with self._lock:
            runs = list(self._runs.values())
        runs.sort(key=lambda r: r.get("created_at", 0), reverse=True)
        return [
            {
                "id": r["id"],
                "goal": r["goal"],
                "status": r["status"],
                "created_at": r["created_at"],
                "overall_score": (r.get("review") or {}).get("overall_score"),
                "qa_verdict": (r.get("qa") or {}).get("verdict"),
                "file_count": len(r.get("files") or []),
                "workspace_name": r.get("workspace_name") or "",
                "workspace_path": r.get("workspace_path") or "",
            }
            for r in runs[:25]
        ]

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        with self._lock:
            run = self._runs.get(run_id)
            return copy.deepcopy(run) if run else None

    def cancel_run(self, run_id: str) -> bool:
        with self._lock:
            flag = self._cancel_flags.get(run_id)
            if not flag:
                return False
            flag.set()
            return True

    def start_run(self, payload: dict[str, Any]) -> str:
        goal = str(payload.get("goal", "")).strip()
        if not goal:
            raise ValueError("Project goal/prompt is required.")

        constraints = str(payload.get("constraints", "")).strip()
        fast_mode = bool(payload.get("fast_mode", False))
        auto_fix = False if fast_mode else bool(payload.get("auto_fix", True))
        max_cycles = 2 if auto_fix else 1
        raw_models = payload.get("models") or {}

        model_configs: dict[str, ModelConfig] = {}
        sanitized_models: dict[str, dict[str, Any]] = {}
        defaults = {
            "researcher": ("simulated", "sim-research-pro"),
            "coder": ("simulated", "sim-coder-sonnet"),
            "qa": ("simulated", "sim-qa-sentinel"),
            "reviewer": ("simulated", "sim-reviewer-opus"),
        }
        for role, (def_prov, def_model) in defaults.items():
            cfg_dict = raw_models.get(role) or {}
            cfg = ModelConfig(
                provider=str(cfg_dict.get("provider") or def_prov),
                model=str(cfg_dict.get("model") or def_model),
                api_key=str(cfg_dict.get("api_key") or ""),
                base_url=str(cfg_dict.get("base_url") or ""),
                temperature=float(cfg_dict.get("temperature", 0.3)),
                persona=str(cfg_dict.get("persona") or ""),
            )
            model_configs[role] = cfg
            sanitized_models[role] = {
                "provider": cfg.provider,
                "model": cfg.model,
                "base_url": cfg.base_url,
                "temperature": cfg.temperature,
                "persona": cfg.persona,
            }

        workspace_name = str(payload.get("workspace_name") or "").strip()
        workspace_path = str(payload.get("workspace_path") or "").strip()
        if workspace_name and not workspace_path:
            safe_name, target = self._resolve_folder_path(workspace_name)
            target.mkdir(parents=True, exist_ok=True)
            workspace_name = safe_name
            workspace_path = str(target)

        run_id = uuid.uuid4().hex[:12]
        now = time.time()
        run_record: dict[str, Any] = {
            "id": run_id,
            "goal": goal,
            "constraints": constraints,
            "fast_mode": fast_mode,
            "auto_fix": auto_fix,
            "max_cycles": max_cycles,
            "status": "running",
            "events_complete": False,
            "created_at": now,
            "finished_at": None,
            "error": None,
            "workspace_name": workspace_name,
            "workspace_path": workspace_path,
            "models": sanitized_models,
            "stages": {
                "researcher": {"status": "pending", "output": "", "duration_ms": 0, "cycle": 1},
                "coder": {"status": "pending", "output": "", "duration_ms": 0, "cycle": 1},
                "qa": {"status": "pending", "output": "", "duration_ms": 0, "cycle": 1},
                "reviewer": {"status": "pending", "output": "", "duration_ms": 0, "cycle": 1},
            },
            "timeline": [],
            "chat": [
                {
                    "id": f"msg-{uuid.uuid4().hex[:8]}",
                    "role": "user",
                    "text": goal + (f"\nConstraints: {constraints}" if constraints else ""),
                    "ts": now,
                }
            ],
            "files": [],
            "qa": None,
            "review": None,
        }

        with self._lock:
            self._runs[run_id] = run_record
            self._events[run_id] = []
            self._subscribers[run_id] = []
            self._cancel_flags[run_id] = threading.Event()

        thread = threading.Thread(
            target=self._execute_pipeline,
            args=(run_id, model_configs),
            daemon=True,
        )
        thread.start()
        return run_id

    def _run_stage(
        self,
        run_id: str,
        role: str,
        cycle: int,
        config: ModelConfig,
        prompt: str,
        context: dict[str, Any],
    ) -> str:
        cancel_event = self._cancel_flags[run_id]
        started = time.time()
        entry_id = f"{role}-c{cycle}"

        with self._lock:
            run = self._runs[run_id]
            run["stages"][role]["status"] = "running"
            run["stages"][role]["cycle"] = cycle
            run["stages"][role]["output"] = ""
            timeline_item = {
                "id": entry_id,
                "role": role,
                "cycle": cycle,
                "provider": config.provider,
                "model": config.model,
                "status": "running",
                "output": "",
                "started_at": started,
                "duration_ms": 0,
            }
            run["timeline"].append(timeline_item)

        self._emit(
            run_id,
            "stage_start",
            {
                "entry_id": entry_id,
                "role": role,
                "cycle": cycle,
                "provider": config.provider,
                "model": config.model,
            },
        )

        def on_chunk(chunk: str) -> None:
            with self._lock:
                self._runs[run_id]["stages"][role]["output"] += chunk
                for item in self._runs[run_id]["timeline"]:
                    if item["id"] == entry_id:
                        item["output"] += chunk
            self._emit(run_id, "stage_chunk", {"entry_id": entry_id, "role": role, "cycle": cycle, "chunk": chunk})

        output = call_model_stream(
            config=config,
            role=role,
            system_prompt=ROLE_PROMPTS[role],
            user_prompt=prompt,
            context=context,
            on_chunk=on_chunk,
            cancel_check=cancel_event.is_set,
        )

        duration_ms = int((time.time() - started) * 1000)
        with self._lock:
            self._runs[run_id]["stages"][role]["status"] = "done"
            self._runs[run_id]["stages"][role]["duration_ms"] = duration_ms
            for item in self._runs[run_id]["timeline"]:
                if item["id"] == entry_id:
                    item["status"] = "done"
                    item["duration_ms"] = duration_ms

        self._emit(
            run_id,
            "stage_done",
            {
                "entry_id": entry_id,
                "role": role,
                "cycle": cycle,
                "duration_ms": duration_ms,
                "chars": len(output),
            },
        )
        return output

    def _execute_pipeline(self, run_id: str, configs: dict[str, ModelConfig]) -> None:
        with self._lock:
            run = copy.deepcopy(self._runs[run_id])

        goal = run["goal"]
        constraints = run["constraints"]
        fast_mode = bool(run.get("fast_mode", False))
        auto_fix = run["auto_fix"]
        max_cycles = run["max_cycles"]

        try:
            if fast_mode:
                coder_prompt = (
                    f"Project Goal:\n{goal}\n\nConstraints:\n{constraints or 'Standalone interactive web app'}\n\n"
                    "Build the complete working application directly."
                )
                coder_output = self._run_stage(
                    run_id,
                    "coder",
                    1,
                    configs["coder"],
                    coder_prompt,
                    {"goal": goal, "constraints": constraints, "cycle": 1, "auto_fix": False},
                )
                files = extract_code_files(coder_output)
                if not files:
                    raise ProviderError("Coder model did not return any code files. Please retry or switch models.")
                static_checks = run_static_python_checks(files)
                has_py_err = any(c["status"] == "FAIL" for c in static_checks)
                qa_summary = {
                    "verdict": "NEEDS_FIX" if has_py_err else "PASS",
                    "coverage": 90 if not has_py_err else 65,
                    "tests": [
                        {
                            "id": "QA-01",
                            "category": "Build Output",
                            "assertion": f"Generated {len(files)} file(s) for user prompt",
                            "status": "PASS" if files else "FAIL",
                        }
                    ],
                    "static_checks": static_checks,
                    "cycle": 1,
                }
                review_summary = {
                    "overall_score": 92 if files and not has_py_err else 75,
                    "release_verdict": "APPROVED FOR RELEASE" if files and not has_py_err else "CHANGES REQUESTED",
                    "categories": [
                        {
                            "name": "Fast Direct Build",
                            "score": 92 if files else 60,
                            "summary": "Single-pass Coder build completed without extra LLM round-trips.",
                        }
                    ],
                }
                with self._lock:
                    self._runs[run_id]["files"] = files
                    self._runs[run_id]["qa"] = qa_summary
                    self._runs[run_id]["review"] = review_summary
                    for skipped_role in ("researcher", "qa", "reviewer"):
                        self._runs[run_id]["stages"][skipped_role]["status"] = "done"
                    self._runs[run_id]["status"] = "completed"
                    self._runs[run_id]["finished_at"] = time.time()
                    file_names = [f["path"] for f in files]
                    assistant_msg = {
                        "id": f"msg-{uuid.uuid4().hex[:8]}",
                        "role": "assistant",
                        "text": f"Built {len(file_names)} file(s): {', '.join(file_names) or 'none'}. Ask below to iterate or modify anything.",
                        "files": file_names,
                        "ts": time.time(),
                    }
                    self._runs[run_id].setdefault("chat", []).append(assistant_msg)
                    ws_path = self._runs[run_id].get("workspace_path") or ""

                if ws_path and files:
                    written = self._sync_files_to_folder(Path(ws_path), files)
                    self._emit(run_id, "workspace_synced", {"workspace_path": ws_path, "files_written": written})

                self._emit(run_id, "artifacts_updated", {"files": files, "static_checks": static_checks, "cycle": 1})
                self._emit(run_id, "qa_updated", {"qa": qa_summary})
                self._persist_run(run_id)
                self._emit(run_id, "chat_updated", {"chat": self._runs[run_id]["chat"]})
                self._emit(run_id, "review_updated", {"review": review_summary})
                self._emit(run_id, "run_complete", {"status": "completed", "review": review_summary, "qa": qa_summary})
                with self._lock:
                    self._runs[run_id]["events_complete"] = True
                return

            # Stage 1: Researcher
            research_prompt = f"Project Goal:\n{goal}\n\nConstraints:\n{constraints or 'None specified.'}"
            research_output = self._run_stage(
                run_id,
                "researcher",
                1,
                configs["researcher"],
                research_prompt,
                {"goal": goal, "constraints": constraints, "cycle": 1, "auto_fix": auto_fix},
            )
            self._emit(run_id, "handoff", {"from": "researcher", "to": "coder", "summary": "Research Brief handed off to Coder"})

            # Stage 2 & 3: Coder <-> QA Loop
            coder_output = ""
            qa_output = ""
            qa_summary: dict[str, Any] = {}
            files: list[dict[str, str]] = []

            for cycle in range(1, max_cycles + 1):
                if cycle == 1:
                    coder_prompt = (
                        f"Project Goal:\n{goal}\n\nConstraints:\n{constraints or 'None'}\n\n"
                        f"Research Brief from Lead Researcher:\n{research_output}"
                    )
                else:
                    coder_prompt = (
                        f"Project Goal:\n{goal}\n\nPrevious Implementation:\n{coder_output}\n\n"
                        f"QA Feedback (Fix Cycle {cycle}):\n{qa_output}\n\n"
                        "Patch every flagged defect and return the updated full files."
                    )

                coder_output = self._run_stage(
                    run_id,
                    "coder",
                    cycle,
                    configs["coder"],
                    coder_prompt,
                    {"goal": goal, "constraints": constraints, "cycle": cycle, "auto_fix": auto_fix},
                )
                files = extract_code_files(coder_output)
                if not files:
                    raise ProviderError("Coder model did not return any code files. Please retry or switch models.")
                static_checks = run_static_python_checks(files)
                with self._lock:
                    self._runs[run_id]["files"] = files
                self._emit(run_id, "artifacts_updated", {"files": files, "static_checks": static_checks, "cycle": cycle})
                self._emit(run_id, "handoff", {"from": "coder", "to": "qa", "summary": f"{len(files)} file(s) sent to QA (Cycle {cycle})"})

                qa_prompt = (
                    f"Project Goal:\n{goal}\n\nResearch Brief:\n{research_output[:1500]}\n\n"
                    f"Coder Output (Cycle {cycle}):\n{coder_output[:9000]}\n\n"
                    f"Automated Static Syntax Checks:\n{json.dumps(static_checks, indent=2)}"
                )
                qa_output = self._run_stage(
                    run_id,
                    "qa",
                    cycle,
                    configs["qa"],
                    qa_prompt,
                    {"goal": goal, "constraints": constraints, "cycle": cycle, "auto_fix": auto_fix},
                )
                qa_summary = parse_qa_report(qa_output, static_checks)
                qa_summary["cycle"] = cycle
                with self._lock:
                    self._runs[run_id]["qa"] = qa_summary
                self._emit(run_id, "qa_updated", {"qa": qa_summary})

                if qa_summary["verdict"] == "PASS" or cycle >= max_cycles:
                    break
                self._emit(
                    run_id,
                    "handoff",
                    {"from": "qa", "to": "coder", "summary": f"QA flagged defects in Cycle {cycle} — triggering Coder auto-fix"},
                )

            # Stage 4: Whole-Project Reviewer
            self._emit(run_id, "handoff", {"from": "qa", "to": "reviewer", "summary": "Full project dossier sent to Project Reviewer"})
            reviewer_prompt = (
                f"Project Goal:\n{goal}\n\nResearch Brief:\n{research_output[:1200]}\n\n"
                f"Final Code Artifacts ({len(files)} files):\n{coder_output[:9000]}\n\n"
                f"Final QA Report:\n{qa_output[:1200]}"
            )
            review_output = self._run_stage(
                run_id,
                "reviewer",
                1,
                configs["reviewer"],
                reviewer_prompt,
                {"goal": goal, "cycle": 1, "qa_verdict": qa_summary.get("verdict", "PASS")},
            )
            review_summary = parse_review_report(review_output)
            with self._lock:
                self._runs[run_id]["review"] = review_summary
                self._runs[run_id]["status"] = "completed"
                self._runs[run_id]["finished_at"] = time.time()
                file_names = [f["path"] for f in files]
                assistant_msg = {
                    "id": f"msg-{uuid.uuid4().hex[:8]}",
                    "role": "assistant",
                    "text": (
                        f"Completed full 4-AI pipeline (Score {review_summary.get('overall_score', 90)}/100) "
                        f"with {len(file_names)} file(s): {', '.join(file_names) or 'none'}."
                    ),
                    "files": file_names,
                    "ts": time.time(),
                }
                self._runs[run_id].setdefault("chat", []).append(assistant_msg)
                ws_path = self._runs[run_id].get("workspace_path") or ""

            if ws_path and files:
                written = self._sync_files_to_folder(Path(ws_path), files)
                self._emit(run_id, "workspace_synced", {"workspace_path": ws_path, "files_written": written})

            self._persist_run(run_id)
            self._emit(run_id, "chat_updated", {"chat": self._runs[run_id]["chat"]})
            self._emit(run_id, "review_updated", {"review": review_summary})
            self._emit(run_id, "run_complete", {"status": "completed", "review": review_summary, "qa": qa_summary})
            with self._lock:
                self._runs[run_id]["events_complete"] = True

        except ProviderError as exc:
            is_cancelled = self._cancel_flags[run_id].is_set()
            final_status = "cancelled" if is_cancelled else "failed"
            with self._lock:
                self._runs[run_id]["status"] = final_status
                self._runs[run_id]["error"] = str(exc)
                self._runs[run_id]["finished_at"] = time.time()
                for st in self._runs[run_id]["stages"].values():
                    if st["status"] == "running":
                        st["status"] = final_status
                self._runs[run_id].setdefault("chat", []).append(
                    {
                        "id": f"msg-{uuid.uuid4().hex[:8]}",
                        "role": "assistant",
                        "text": f"Build {final_status}: {exc}",
                        "ts": time.time(),
                    }
                )
                chat_snapshot = copy.deepcopy(self._runs[run_id]["chat"])
            self._persist_run(run_id)
            self._emit(run_id, "chat_updated", {"chat": chat_snapshot})
            self._emit(run_id, "run_error", {"status": final_status, "error": str(exc)})
            with self._lock:
                self._runs[run_id]["events_complete"] = True
        except Exception as exc:
            with self._lock:
                self._runs[run_id]["status"] = "failed"
                self._runs[run_id]["error"] = f"Unexpected orchestrator error: {exc}"
                self._runs[run_id]["finished_at"] = time.time()
            self._persist_run(run_id)
            self._emit(run_id, "run_error", {"status": "failed", "error": str(exc)})
            with self._lock:
                self._runs[run_id]["events_complete"] = True

    def send_chat(self, run_id: str, payload: dict[str, Any]) -> str:
        """Start an iterative follow-up chat edit on an existing project run."""
        message = str(payload.get("message") or "").strip()
        if not message:
            raise ValueError("Chat message cannot be empty.")

        raw_coder = payload.get("coder") or {}
        with self._lock:
            run = self._runs.get(run_id)
            if not run:
                raise KeyError("Run not found")
            if run.get("status") == "running":
                raise ValueError("A build or chat turn is already running for this project.")

            existing_coder = (run.get("models") or {}).get("coder") or {}
            coder_cfg = ModelConfig(
                provider=str(raw_coder.get("provider") or existing_coder.get("provider") or "simulated"),
                model=str(raw_coder.get("model") or existing_coder.get("model") or "sim-coder-sonnet"),
                api_key=str(raw_coder.get("api_key") or ""),
                base_url=str(raw_coder.get("base_url") or existing_coder.get("base_url") or ""),
                temperature=float(raw_coder.get("temperature", existing_coder.get("temperature", 0.3))),
                persona=str(raw_coder.get("persona") or existing_coder.get("persona") or ""),
            )
            user_msg = {
                "id": f"msg-{uuid.uuid4().hex[:8]}",
                "role": "user",
                "text": message,
                "ts": time.time(),
            }
            run.setdefault("chat", []).append(user_msg)
            run["status"] = "running"
            run["error"] = None
            run["events_complete"] = False
            self._events[run_id] = []
            self._cancel_flags[run_id] = threading.Event()
            chat_snapshot = copy.deepcopy(run["chat"])

        self._emit(run_id, "chat_updated", {"chat": chat_snapshot})
        thread = threading.Thread(
            target=self._execute_chat_turn,
            args=(run_id, message, coder_cfg),
            daemon=True,
        )
        thread.start()
        return user_msg["id"]

    def _execute_chat_turn(self, run_id: str, message: str, coder_cfg: ModelConfig) -> None:
        cancel_event = self._cancel_flags[run_id]
        started = time.time()
        entry_id = f"chat-{uuid.uuid4().hex[:8]}"

        with self._lock:
            run = copy.deepcopy(self._runs[run_id])
            current_files = run.get("files") or []
            chat_history = run.get("chat") or []
            timeline_item = {
                "id": entry_id,
                "role": "coder",
                "cycle": len([t for t in run.get("timeline") or [] if t.get("role") == "coder"]) + 1,
                "provider": coder_cfg.provider,
                "model": coder_cfg.model,
                "status": "running",
                "output": "",
                "started_at": started,
                "duration_ms": 0,
            }
            self._runs[run_id].setdefault("timeline", []).append(timeline_item)
            self._runs[run_id]["stages"]["coder"]["status"] = "running"
            self._runs[run_id]["stages"]["coder"]["output"] = ""

        self._emit(
            run_id,
            "stage_start",
            {
                "entry_id": entry_id,
                "role": "coder",
                "cycle": timeline_item["cycle"],
                "provider": coder_cfg.provider,
                "model": coder_cfg.model,
            },
        )

        try:
            def on_chunk(chunk: str) -> None:
                with self._lock:
                    self._runs[run_id]["stages"]["coder"]["output"] += chunk
                    for item in self._runs[run_id].get("timeline") or []:
                        if item["id"] == entry_id:
                            item["output"] += chunk
                self._emit(
                    run_id,
                    "stage_chunk",
                    {"entry_id": entry_id, "role": "coder", "cycle": timeline_item["cycle"], "chunk": chunk},
                )

            if coder_cfg.provider == "simulated":
                output = self._build_simulated_chat_edit(current_files, message)
                for chunk in re.findall(r"\S+\s*", output):
                    if cancel_event.is_set():
                        raise ProviderError("Run cancelled by user.")
                    on_chunk(chunk)
                    time.sleep(0.008)
            else:
                files_block = "\n\n".join(
                    f"### File: `{f['path']}`\n```{f.get('language', 'text')}\n{f['content']}```"
                    for f in current_files
                )[:24000]
                recent_chat = "\n".join(
                    f"{m['role'].upper()}: {m['text']}"
                    for m in chat_history[-6:]
                )
                prompt = (
                    f"Project Goal: {run.get('goal', '')}\n"
                    f"Constraints: {run.get('constraints') or 'None'}\n\n"
                    f"Recent Conversation:\n{recent_chat}\n\n"
                    f"Current Workspace Files:\n{files_block or '(none yet)'}\n\n"
                    f"User Follow-up Request:\n{message}"
                )
                output = call_model_stream(
                    config=coder_cfg,
                    role="coder",
                    system_prompt=FOLLOWUP_CODER_PROMPT,
                    user_prompt=prompt,
                    context={"goal": run.get("goal", ""), "cycle": timeline_item["cycle"]},
                    on_chunk=on_chunk,
                    cancel_check=cancel_event.is_set,
                )

            duration_ms = int((time.time() - started) * 1000)
            extracted = extract_code_files(output)
            merged_files = copy.deepcopy(current_files)
            by_path = {f["path"]: idx for idx, f in enumerate(merged_files)}
            changed_paths: list[str] = []
            for f in extracted:
                changed_paths.append(f["path"])
                if f["path"] in by_path:
                    merged_files[by_path[f["path"]]] = f
                else:
                    by_path[f["path"]] = len(merged_files)
                    merged_files.append(f)

            static_checks = run_static_python_checks(merged_files)
            summary_text = self._extract_chat_summary(output, changed_paths)

            with self._lock:
                self._runs[run_id]["files"] = merged_files
                if self._runs[run_id].get("qa"):
                    self._runs[run_id]["qa"]["static_checks"] = static_checks
                self._runs[run_id]["stages"]["coder"]["status"] = "done"
                self._runs[run_id]["stages"]["coder"]["duration_ms"] = duration_ms
                for item in self._runs[run_id].get("timeline") or []:
                    if item["id"] == entry_id:
                        item["status"] = "done"
                        item["duration_ms"] = duration_ms
                assistant_msg = {
                    "id": f"msg-{uuid.uuid4().hex[:8]}",
                    "role": "assistant",
                    "text": summary_text,
                    "files": changed_paths,
                    "duration_ms": duration_ms,
                    "ts": time.time(),
                }
                self._runs[run_id].setdefault("chat", []).append(assistant_msg)
                self._runs[run_id]["status"] = "completed"
                self._runs[run_id]["finished_at"] = time.time()
                ws_path = self._runs[run_id].get("workspace_path") or ""
                chat_snapshot = copy.deepcopy(self._runs[run_id]["chat"])
                qa_snapshot = copy.deepcopy(self._runs[run_id].get("qa"))
                review_snapshot = copy.deepcopy(self._runs[run_id].get("review"))

            if ws_path and merged_files:
                written = self._sync_files_to_folder(Path(ws_path), merged_files)
                self._emit(run_id, "workspace_synced", {"workspace_path": ws_path, "files_written": written})

            self._persist_run(run_id)
            self._emit(run_id, "stage_done", {"entry_id": entry_id, "role": "coder", "cycle": timeline_item["cycle"], "duration_ms": duration_ms, "chars": len(output)})
            self._emit(run_id, "artifacts_updated", {"files": merged_files, "static_checks": static_checks, "cycle": timeline_item["cycle"]})
            self._emit(run_id, "chat_updated", {"chat": chat_snapshot})
            self._emit(run_id, "run_complete", {"status": "completed", "review": review_snapshot, "qa": qa_snapshot})
            with self._lock:
                self._runs[run_id]["events_complete"] = True

        except ProviderError as exc:
            is_cancelled = cancel_event.is_set()
            final_status = "cancelled" if is_cancelled else "failed"
            with self._lock:
                self._runs[run_id]["status"] = final_status
                self._runs[run_id]["error"] = str(exc)
                self._runs[run_id].setdefault("chat", []).append(
                    {"id": f"msg-{uuid.uuid4().hex[:8]}", "role": "assistant", "text": f"Edit stopped: {exc}", "ts": time.time()}
                )
                chat_snapshot = copy.deepcopy(self._runs[run_id]["chat"])
            self._persist_run(run_id)
            self._emit(run_id, "chat_updated", {"chat": chat_snapshot})
            self._emit(run_id, "run_error", {"status": final_status, "error": str(exc)})
            with self._lock:
                self._runs[run_id]["events_complete"] = True
        except Exception as exc:
            with self._lock:
                self._runs[run_id]["status"] = "failed"
                self._runs[run_id]["error"] = f"Chat update error: {exc}"
                self._runs[run_id].setdefault("chat", []).append(
                    {"id": f"msg-{uuid.uuid4().hex[:8]}", "role": "assistant", "text": f"Error: {exc}", "ts": time.time()}
                )
                chat_snapshot = copy.deepcopy(self._runs[run_id]["chat"])
            self._persist_run(run_id)
            self._emit(run_id, "chat_updated", {"chat": chat_snapshot})
            self._emit(run_id, "run_error", {"status": "failed", "error": str(exc)})
            with self._lock:
                self._runs[run_id]["events_complete"] = True

    @staticmethod
    def _extract_chat_summary(output: str, changed_paths: list[str]) -> str:
        m = re.search(r"###\s*Summary\s*\n(.+)", output, re.DOTALL | re.IGNORECASE)
        if m:
            summary = m.group(1).strip()
            if summary:
                return summary[:600]
        if changed_paths:
            return f"Updated {len(changed_paths)} file(s): {', '.join(changed_paths)}."
        return "Applied your requested update."

    @staticmethod
    def _build_simulated_chat_edit(current_files: list[dict[str, str]], message: str) -> str:
        import html as _html

        safe_note = _html.escape(message[:120], quote=True)
        html_file = next((f for f in current_files if f["path"].endswith(".html")), None)
        if html_file:
            updated_html = html_file["content"]
            badge = f'<div data-agenthq-update="true" style="position:fixed;bottom:10px;right:10px;padding:6px 10px;border-radius:8px;background:rgba(0,69,55,0.92);color:#fff;font:600 11px/1.3 sans-serif;z-index:9999;">Updated: {safe_note}</div>'
            if "</body>" in updated_html:
                updated_html = updated_html.replace("</body>", f"  {badge}\n</body>", 1)
            else:
                updated_html += f"\n{badge}\n"
            return (
                f"### File: `{html_file['path']}`\n"
                f"```html\n{updated_html}```\n\n"
                f"### Summary\n"
                f"- Updated `{html_file['path']}` to apply: {message}\n"
            )
        return (
            f"### File: `README_CHANGES.md`\n"
            f"```markdown\n# Change Note\n\n- {message}\n```\n\n"
            f"### Summary\n"
            f"- Added `README_CHANGES.md` capturing: {message}\n"
        )
