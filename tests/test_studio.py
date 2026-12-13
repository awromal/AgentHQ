"""Unit and HTTP integration tests for AgentHQ."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
import zipfile
import io
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from orchestrator import (
    RunManager,
    extract_code_files,
    parse_qa_report,
    parse_review_report,
    run_static_python_checks,
)
from providers import ModelConfig, ProviderError, call_model_stream
from server import STATIC_DIR, create_handler
from sim_builder import build_prompt_driven_simulation


class TestPromptDrivenBuilder(unittest.TestCase):
    def test_custom_prompts_build_matching_apps_not_presets(self) -> None:
        prompts = [
            ("build a pomodoro timer", "Focus Session", "pomodoro"),
            ("build a snake game", "<canvas id=\"game\"", "snake"),
            ("build a weather dashboard", "citySelect", "weather"),
            ("build a recipe organizer", "Recipe", "custom"),
        ]
        for goal, expected_ui_token, expected_kind in prompts:
            coder_out = build_prompt_driven_simulation(
                role="coder",
                goal=goal,
                constraints="",
                cycle=2,
                auto_fix=True,
                builders={
                    "notepad": lambda c, a: "",
                    "ecommerce": lambda c, a: "",
                    "todo": lambda c: "",
                    "calculator": lambda c: "",
                },
            )
            files = extract_code_files(coder_out)
            html_file = next(f for f in files if f["path"] == "index.html")
            core_file = next(f for f in files if f["path"] == "src/core.py")
            self.assertIn(expected_ui_token, html_file["content"])
            self.assertIn(f"APP_KIND = {expected_kind!r}", core_file["content"])
            checks = run_static_python_checks(files)
            self.assertTrue(all(c["status"] == "PASS" for c in checks))


class TestParsersAndChecks(unittest.TestCase):
    def test_extract_code_files_and_ast_checks(self) -> None:
        sample = (
            "### File: `src/ok.py`\n"
            "```python\n"
            "def add(a: int, b: int) -> int:\n"
            "    return a + b\n"
            "```\n\n"
            "### File: `src/bad.py`\n"
            "```python\n"
            "def broken(:\n"
            "    pass\n"
            "```\n"
        )
        files = extract_code_files(sample)
        self.assertEqual(len(files), 2)
        self.assertEqual(files[0]["path"], "src/ok.py")
        checks = run_static_python_checks(files)
        self.assertEqual(checks[0]["status"], "PASS")
        self.assertEqual(checks[1]["status"], "FAIL")

    def test_extract_code_files_handles_unclosed_fence_and_raw_html(self) -> None:
        truncated = "### File: `index.html`\n```html\n<!DOCTYPE html><html><body><script>const x = 1;"
        files = extract_code_files(truncated)
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0]["path"], "index.html")
        self.assertIn("</script>", files[0]["content"])
        self.assertIn("</html>", files[0]["content"])

        raw_html = "Here is the app:\n<!DOCTYPE html><html><body><h1>Hi</h1></body></html>"
        raw_files = extract_code_files(raw_html)
        self.assertEqual(len(raw_files), 1)
        self.assertEqual(raw_files[0]["path"], "index.html")

    def test_parse_qa_report_forces_needs_fix_on_ast_failure(self) -> None:
        qa_md = (
            "**Verdict:** PASS\n"
            "**Coverage Estimate:** 90%\n"
            "| ID | Category | Assertion | Status |\n"
            "| --- | --- | --- | --- |\n"
            "| QA-1 | Unit | Basic | PASS |\n"
        )
        parsed = parse_qa_report(qa_md, [{"file": "bad.py", "status": "FAIL", "detail": "SyntaxError"}])
        self.assertEqual(parsed["verdict"], "NEEDS_FIX")
        self.assertEqual(parsed["coverage"], 90)
        self.assertEqual(len(parsed["tests"]), 1)

    def test_parse_review_report(self) -> None:
        review_md = (
            "**Overall Score:** 93/100\n"
            "**Release Verdict:** APPROVED FOR RELEASE\n"
            "- **Architecture & Modularity:** 95/100 — Clean separation.\n"
            "- **Code Quality & Maintainability:** 92/100 — Well typed.\n"
        )
        parsed = parse_review_report(review_md)
        self.assertEqual(parsed["overall_score"], 93)
        self.assertIn("APPROVED", parsed["release_verdict"])
        self.assertEqual(len(parsed["categories"]), 2)


class TestProviderValidation(unittest.TestCase):
    def test_missing_api_key_raises_provider_error(self) -> None:
        with self.assertRaises(ProviderError):
            call_model_stream(
                config=ModelConfig(provider="openai", model="gpt-4o", api_key=""),
                role="researcher",
                system_prompt="sys",
                user_prompt="usr",
                context={},
                on_chunk=lambda _: None,
                cancel_check=lambda: False,
            )


class TestOrchestratorAndServer(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.manager = RunManager(Path(self.tmp.name), workspace_root=Path(self.tmp.name) / "projects")
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(self.manager, STATIC_DIR))
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def _get(self, path: str):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=5) as resp:
            return resp.status, resp.headers, resp.read()

    def test_static_and_catalog_endpoints(self) -> None:
        status, headers, body = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers.get("Content-Type", ""))
        self.assertIn(b"AgentHQ", body)

        status, headers, js_body = self._get("/app.js")
        self.assertEqual(status, 200)
        self.assertIn("javascript", headers.get("Content-Type", ""))
        self.assertIn(b"ROLE_DEFS", js_body)

        status, _, health_raw = self._get("/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(health_raw)["ok"])

        status, _, prov_raw = self._get("/api/providers")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(len(json.loads(prov_raw)["providers"]), 4)

    def test_full_simulated_multi_ai_pipeline_with_autofix_and_export(self) -> None:
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/runs",
            data=json.dumps({
                "goal": "Build a thread-safe URL shortener API with rate limiting",
                "constraints": "Zero external deps",
                "auto_fix": True,
                "models": {
                    "researcher": {"provider": "simulated", "model": "sim-research-pro"},
                    "coder": {"provider": "simulated", "model": "sim-coder-sonnet"},
                    "qa": {"provider": "simulated", "model": "sim-qa-sentinel"},
                    "reviewer": {"provider": "simulated", "model": "sim-reviewer-opus"},
                },
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            self.assertEqual(resp.status, 201)
            run_id = json.loads(resp.read())["run_id"]

        # Read live SSE stream until run_complete arrives
        seen_types = []
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/api/runs/{run_id}/stream", timeout=20) as stream:
            for raw_line in stream:
                line = raw_line.decode("utf-8").strip()
                if line.startswith("data:"):
                    evt = json.loads(line[5:].strip())
                    seen_types.append(evt["type"])
                    if evt["type"] in ("run_complete", "run_error"):
                        break

        self.assertIn("review_updated", seen_types)
        self.assertIn("run_complete", seen_types)

        _, _, raw = self._get(f"/api/runs/{run_id}")
        run = json.loads(raw)["run"]

        self.assertIsNotNone(run)
        self.assertEqual(run["status"], "completed")
        # Expect 6 timeline entries: researcher(1), coder(1), qa(1), coder(2), qa(2), reviewer(1)
        self.assertEqual(len(run["timeline"]), 6)
        self.assertEqual(run["qa"]["verdict"], "PASS")
        self.assertEqual(run["qa"]["cycle"], 2)
        self.assertGreaterEqual(len(run["files"]), 3)
        self.assertGreaterEqual(run["review"]["overall_score"], 90)

        # Verify Live Application Preview endpoint
        status, headers, preview_bytes = self._get(f"/preview/{run_id}")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers.get("Content-Type", ""))
        self.assertIn(b"<!DOCTYPE html>", preview_bytes)

        # Verify ZIP and Markdown exports
        status, _, zip_bytes = self._get(f"/api/runs/{run_id}/export?format=zip")
        self.assertEqual(status, 200)
        with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
            names = zf.namelist()
            self.assertIn("PROJECT_REVIEW.md", names)
            self.assertIn("src/core.py", names)

        status, _, md_bytes = self._get(f"/api/runs/{run_id}/export?format=markdown")
        self.assertEqual(status, 200)
        self.assertIn(b"REVIEWER", md_bytes)

        # Verify API keys are never persisted on disk
        persisted = json.loads((Path(self.tmp.name) / f"{run_id}.json").read_text(encoding="utf-8"))
        for role_cfg in persisted["models"].values():
            self.assertNotIn("api_key", role_cfg)

    def test_fast_mode_runs_single_coder_step(self) -> None:
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/runs",
            data=json.dumps({
                "goal": "build a blog application",
                "fast_mode": True,
                "models": {"coder": {"provider": "simulated", "model": "sim-coder-sonnet"}},
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            self.assertEqual(resp.status, 201)
            run_id = json.loads(resp.read())["run_id"]

        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/api/runs/{run_id}/stream", timeout=15) as stream:
            for raw_line in stream:
                line = raw_line.decode("utf-8").strip()
                if line.startswith("data:") and json.loads(line[5:].strip())["type"] in ("run_complete", "run_error"):
                    break

        _, _, raw = self._get(f"/api/runs/{run_id}")
        run = json.loads(raw)["run"]
        self.assertEqual(run["status"], "completed")
        self.assertEqual(len(run["timeline"]), 1)
        self.assertEqual(run["timeline"][0]["role"], "coder")
        self.assertGreaterEqual(len(run["files"]), 1)

    def test_workspace_folder_creation_followup_chat_and_file_sync(self) -> None:
        # 1. Create an empty workspace folder first
        create_req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/projects",
            data=json.dumps({"name": "my-vscode-app"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(create_req, timeout=5) as resp:
            self.assertEqual(resp.status, 201)
            folder_info = json.loads(resp.read())
        folder_path = Path(folder_info["folder_path"])
        self.assertTrue(folder_path.is_dir())

        # 2. Build inside that folder
        build_req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/runs",
            data=json.dumps({
                "goal": "build a simple todo app",
                "fast_mode": True,
                "workspace_name": folder_info["folder_name"],
                "workspace_path": str(folder_path),
                "models": {"coder": {"provider": "simulated", "model": "sim-coder-sonnet"}},
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(build_req, timeout=5) as resp:
            self.assertEqual(resp.status, 201)
            run_id = json.loads(resp.read())["run_id"]

        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/api/runs/{run_id}/stream", timeout=15) as stream:
            for raw_line in stream:
                line = raw_line.decode("utf-8").strip()
                if line.startswith("data:") and json.loads(line[5:].strip())["type"] in ("run_complete", "run_error"):
                    break

        self.assertTrue((folder_path / "index.html").is_file())
        self.assertTrue((folder_path / "src" / "core.py").is_file())

        # 3. Follow-up chat edit updates files and syncs to disk
        chat_req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/runs/{run_id}/chat",
            data=json.dumps({
                "message": "Add dark mode toggle button",
                "coder": {"provider": "simulated", "model": "sim-coder-sonnet"},
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(chat_req, timeout=5) as resp:
            self.assertEqual(resp.status, 202)

        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/api/runs/{run_id}/stream", timeout=15) as stream:
            for raw_line in stream:
                line = raw_line.decode("utf-8").strip()
                if line.startswith("data:") and json.loads(line[5:].strip())["type"] in ("run_complete", "run_error"):
                    break

        self.assertIn("Add dark mode toggle button", (folder_path / "index.html").read_text(encoding="utf-8"))

        # 4. Direct IDE file save syncs to disk, and traversal is rejected
        save_req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/runs/{run_id}/files",
            data=json.dumps({"path": "src/notes.py", "content": "NOTE = 'saved'\n"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(save_req, timeout=5) as resp:
            self.assertEqual(resp.status, 200)
        self.assertEqual((folder_path / "src" / "notes.py").read_text(encoding="utf-8"), "NOTE = 'saved'\n")

        bad_req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/runs/{run_id}/files",
            data=json.dumps({"path": "../escape.py", "content": "x = 1"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(bad_req, timeout=5)
        self.assertEqual(ctx.exception.code, 400)

    def test_preview_inlines_and_serves_multifile_css_and_js(self) -> None:
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/runs",
            data=json.dumps({
                "goal": "build a simple todo app",
                "fast_mode": True,
                "models": {"coder": {"provider": "simulated", "model": "sim-coder-sonnet"}},
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            run_id = json.loads(resp.read())["run_id"]
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/api/runs/{run_id}/stream", timeout=15) as stream:
            for raw_line in stream:
                line = raw_line.decode("utf-8").strip()
                if line.startswith("data:") and json.loads(line[5:].strip())["type"] in ("run_complete", "run_error"):
                    break

        for fpath, content in [
            ("index.html", "<!DOCTYPE html><html><head><link rel=\"stylesheet\" href=\"styles.css\"></head><body><h1>Shop</h1><script src=\"script.js\"></script></body></html>"),
            ("styles.css", "body { background: #123456; }"),
            ("script.js", "console.log('shop-ready');"),
        ]:
            save_req = urllib.request.Request(
                f"http://127.0.0.1:{self.port}/api/runs/{run_id}/files",
                data=json.dumps({"path": fpath, "content": content}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urllib.request.urlopen(save_req, timeout=5).close()

        status, _, html_bytes = self._get(f"/preview/{run_id}")
        self.assertEqual(status, 200)
        html_text = html_bytes.decode("utf-8")
        self.assertIn("background: #123456", html_text)
        self.assertIn("shop-ready", html_text)
        self.assertNotIn('href="styles.css"', html_text)

        status_css, headers_css, css_bytes = self._get(f"/preview/{run_id}/styles.css")
        self.assertEqual(status_css, 200)
        self.assertIn("text/css", headers_css.get("Content-Type", ""))
        self.assertIn(b"#123456", css_bytes)


if __name__ == "__main__":
    unittest.main(verbosity=2)
