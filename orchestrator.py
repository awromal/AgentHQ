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


PRESET_PROJECTS = [
    {
        "id": "ecommerce-store",
        "title": "Minimalist E-Commerce Store with Bag & Checkout",
        "prompt": "Build an e-commerce application from scratch with product catalog, live search, category filtering, slide-out shopping cart drawer, promo code discounts, and interactive checkout modal.",
        "constraints": "Complete standalone HTML5/CSS/JS web application runnable in live browser preview, clean monochrome design, zero external runtime dependencies.",
    },
    {
        "id": "kanban-sync",
        "title": "Interactive Kanban Task Management App",
        "prompt": "Build a Kanban task workflow engine with priority sorting, WIP limits per column, deterministic state transitions, and offline-safe serialization.",
        "constraints": "Enforce WIP limits, prevent invalid column jumps, and include edge-case tests.",
    },
    {
        "id": "url-shortener",
        "title": "Rate-Limited URL Shortener API",
        "prompt": "Build a thread-safe URL shortener service with token-bucket rate limiting, custom short-code validation, click telemetry, and unit tests.",
        "constraints": "Zero external dependencies; strict input validation; clean modular separation.",
    },
]

ROLE_PROMPTS = {
    "researcher": (
        "You are the Lead AI Researcher in a 4-model engineering team. "
        "Analyze the user's goal and constraints. Produce a crisp, actionable Research Brief in Markdown covering: "
        "1) Problem Framing & Stack, 2) Functional Requirements, 3) Modular Architecture Blueprint, "
        "4) Key Risks & Mitigations, and 5) Acceptance Criteria for the Coder and QA Engineer."
    ),
    "coder": (
        "You are the Lead AI Software Engineer in a 4-model engineering team. "
        "Implement the complete, production-ready application cleanly based on the Research Brief (and QA feedback if this is a fix cycle). "
        "If building a web application or e-commerce store, generate a fully working, standalone HTML/CSS/JS application runnable in browser with interactive UI, state management, and real functional buttons (e.g. cart drawer, checkout modal, search, filters) formatted as:\n"
        "### File: `index.html`\n"
        "```html\n...complete code...\n```\n\n"
        "And any supporting modules or unit tests formatted as:\n"
        "### File: `src/core.py`\n"
        "```python\n...code...\n```\n"
        "Write modular, production-quality, well-documented code and unit tests."
    ),
    "qa": (
        "You are the Principal QA & Security Engineer in a 4-model engineering team. "
        "Audit the Coder's files against the Research Brief and user requirements. "
        "You MUST include:\n"
        "- A line `**Verdict:** PASS` or `**Verdict:** NEEDS_FIX`\n"
        "- A line `**Coverage Estimate:** <N>%`\n"
        "- A Markdown `## Test Matrix` table with columns `| ID | Category | Assertion | Status |` where Status is PASS, FAIL, or WARN\n"
        "- A `## Defects Found` section listing concrete issues and severity, or 'None'."
    ),
    "reviewer": (
        "You are the Principal Project Reviewer & Architect in a 4-model engineering team. "
        "Review the ENTIRE project end-to-end: original goal, Research Brief, all code iterations, and QA reports. "
        "You MUST include:\n"
        "- A line `**Overall Score:** <N>/100`\n"
        "- A line `**Release Verdict:** APPROVED FOR RELEASE` or `CHANGES REQUESTED`\n"
        "- A `## Scorecard Breakdown` section with bullets `- **<Category>:** <N>/100 — <reason>` for "
        "Architecture & Modularity, Code Quality & Maintainability, QA Coverage & Verification, and Security & Robustness\n"
        "- `## Cross-Agent Synthesis` and `## Recommendations for Next Iteration`."
    ),
}


def extract_code_files(markdown_text: str) -> list[dict[str, str]]:
    """Extract `### File: path` + fenced code blocks from Coder output."""
    pattern = re.compile(
        r"(?:^|\n)#{2,4}\s*File:\s*`?([^\n`]+?)`?\s*\n```([a-zA-Z0-9_+-]*)\n(.*?)```",
        re.DOTALL,
    )
    files: list[dict[str, str]] = []
    seen: dict[str, int] = {}
    for match in pattern.finditer(markdown_text):
        path = match.group(1).strip().lstrip("./")
        lang = (match.group(2) or "text").strip().lower()
        content = match.group(3).rstrip() + "\n"
        entry = {"path": path, "language": lang or "text", "content": content}
        if path in seen:
            files[seen[path]] = entry
        else:
            seen[path] = len(files)
            files.append(entry)

    # Fallback if model used bare fenced blocks without File headers
    if not files:
        bare = re.compile(r"```([a-zA-Z0-9_+-]*)\n(.*?)```", re.DOTALL)
        for idx, m in enumerate(bare.finditer(markdown_text), start=1):
            lang = (m.group(1) or "text").strip().lower()
            ext = {"python": "py", "javascript": "js", "typescript": "ts", "html": "html", "css": "css"}.get(lang, "txt")
            files.append({"path": f"snippet_{idx}.{ext}", "language": lang or "text", "content": m.group(2).rstrip() + "\n"})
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

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._runs: dict[str, dict[str, Any]] = {}
        self._events: dict[str, list[dict[str, Any]]] = {}
        self._subscribers: dict[str, list[queue.Queue]] = {}
        self._cancel_flags: dict[str, threading.Event] = {}
        self._load_persisted_runs()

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
        auto_fix = bool(payload.get("auto_fix", True))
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

        run_id = uuid.uuid4().hex[:12]
        run_record: dict[str, Any] = {
            "id": run_id,
            "goal": goal,
            "constraints": constraints,
            "auto_fix": auto_fix,
            "max_cycles": max_cycles,
            "status": "running",
            "events_complete": False,
            "created_at": time.time(),
            "finished_at": None,
            "error": None,
            "models": sanitized_models,
            "stages": {
                "researcher": {"status": "pending", "output": "", "duration_ms": 0, "cycle": 1},
                "coder": {"status": "pending", "output": "", "duration_ms": 0, "cycle": 1},
                "qa": {"status": "pending", "output": "", "duration_ms": 0, "cycle": 1},
                "reviewer": {"status": "pending", "output": "", "duration_ms": 0, "cycle": 1},
            },
            "timeline": [],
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
        auto_fix = run["auto_fix"]
        max_cycles = run["max_cycles"]

        try:
            # Stage 1: Researcher
            research_prompt = f"Project Goal:\n{goal}\n\nConstraints:\n{constraints or 'None specified.'}"
            research_output = self._run_stage(
                run_id,
                "researcher",
                1,
                configs["researcher"],
                research_prompt,
                {"goal": goal, "cycle": 1, "auto_fix": auto_fix},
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
                    {"goal": goal, "cycle": cycle, "auto_fix": auto_fix},
                )
                files = extract_code_files(coder_output)
                static_checks = run_static_python_checks(files)
                with self._lock:
                    self._runs[run_id]["files"] = files
                self._emit(run_id, "artifacts_updated", {"files": files, "static_checks": static_checks, "cycle": cycle})
                self._emit(run_id, "handoff", {"from": "coder", "to": "qa", "summary": f"{len(files)} file(s) sent to QA (Cycle {cycle})"})

                qa_prompt = (
                    f"Project Goal:\n{goal}\n\nResearch Brief:\n{research_output}\n\n"
                    f"Coder Output (Cycle {cycle}):\n{coder_output}\n\n"
                    f"Automated Static Syntax Checks:\n{json.dumps(static_checks, indent=2)}"
                )
                qa_output = self._run_stage(
                    run_id,
                    "qa",
                    cycle,
                    configs["qa"],
                    qa_prompt,
                    {"goal": goal, "cycle": cycle, "auto_fix": auto_fix},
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
                f"Project Goal:\n{goal}\n\nResearch Brief:\n{research_output}\n\n"
                f"Final Code Artifacts ({len(files)} files):\n{coder_output}\n\n"
                f"Final QA Report:\n{qa_output}"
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

            self._persist_run(run_id)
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
            self._persist_run(run_id)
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
