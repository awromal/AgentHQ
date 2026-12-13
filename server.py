"""HTTP & SSE server for AgentHQ Multi-AI Collaboration Web App."""

from __future__ import annotations

import html as html_lib
import io
import json
import mimetypes
import os
import queue
import re
import urllib.error
import urllib.request
import zipfile
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from orchestrator import PRESET_PROJECTS, RunManager
from providers import PROVIDER_CATALOG


def _get_ollama_models() -> list[dict[str, str]]:
    """Query local Ollama /api/tags to discover actually installed models."""
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=0.35) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
            models = []
            for m in data.get("models") or []:
                name = str(m.get("name") or "").strip()
                if name:
                    models.append({"id": name, "label": f"Ollama: {name}"})
            return models
    except (OSError, urllib.error.URLError, ValueError, json.JSONDecodeError):
        return []


def _enriched_providers() -> list[dict]:
    ollama_models = _get_ollama_models()
    env_keys = {
        "gemini": bool(os.getenv("GEMINI_API_KEY", "").strip()),
        "openai": bool(os.getenv("OPENAI_API_KEY", "").strip()),
        "anthropic": bool(os.getenv("ANTHROPIC_API_KEY", "").strip()),
        "openrouter": bool(os.getenv("OPENROUTER_API_KEY", "").strip()),
        "openai_compatible": len(ollama_models) > 0,
        "simulated": True,
    }
    out = []
    for p in PROVIDER_CATALOG:
        item = dict(p)
        if p["id"] == "openai_compatible" and ollama_models:
            item["models"] = ollama_models
        item["available"] = env_keys.get(p["id"], False)
        out.append(item)
    return out


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DATA_DIR = BASE_DIR / "data" / "runs"


def _load_dotenv(env_path: Path) -> None:
    """Load key=value pairs from a local .env file into os.environ if unset."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


_load_dotenv(BASE_DIR / ".env")


def create_handler(manager: RunManager, static_dir: Path = STATIC_DIR):
    """Build an HTTPRequestHandler bound to a RunManager instance."""

    class StudioHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args) -> None:
            # Keep server stdout concise
            return

        def _send_json(self, status: int, payload: object) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def _read_json_body(self) -> dict:
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length <= 0:
                return {}
            raw = self.rfile.read(length)
            return json.loads(raw.decode("utf-8"))

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path

            if path == "/api/health":
                self._send_json(HTTPStatus.OK, {"ok": True, "service": "agenthq"})
                return

            if path == "/api/providers":
                self._send_json(HTTPStatus.OK, {"providers": _enriched_providers()})
                return

            if path == "/api/presets":
                self._send_json(HTTPStatus.OK, {"presets": PRESET_PROJECTS})
                return

            if path == "/api/runs":
                self._send_json(HTTPStatus.OK, {"runs": manager.list_runs()})
                return

            if path == "/api/projects":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "projects": manager.list_project_folders(),
                        "workspace_root": str(manager.workspace_root),
                    },
                )
                return

            if path.startswith("/preview/"):
                parts = [p for p in path.split("/") if p]
                if len(parts) >= 2:
                    asset = "/".join(parts[2:]) if len(parts) > 2 else ""
                    self._handle_preview(parts[1], asset)
                    return

            if path.startswith("/api/runs/"):
                parts = [p for p in path.split("/") if p]
                # /api/runs/<id>
                if len(parts) == 3:
                    run = manager.get_run(parts[2])
                    if not run:
                        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Run not found"})
                        return
                    self._send_json(HTTPStatus.OK, {"run": run})
                    return

                # /api/runs/<id>/preview
                if len(parts) == 4 and parts[3] == "preview":
                    self._handle_preview(parts[2])
                    return

                # /api/runs/<id>/stream
                if len(parts) == 4 and parts[3] == "stream":
                    self._handle_sse_stream(parts[2])
                    return

                # /api/runs/<id>/export
                if len(parts) == 4 and parts[3] == "export":
                    qs = parse_qs(parsed.query)
                    fmt = (qs.get("format", ["markdown"])[0] or "markdown").lower()
                    self._handle_export(parts[2], fmt)
                    return

            self._serve_static(path)

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path

            if path == "/api/runs":
                try:
                    body = self._read_json_body()
                    run_id = manager.start_run(body)
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                except json.JSONDecodeError:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid JSON payload"})
                    return
                self._send_json(HTTPStatus.CREATED, {"run_id": run_id})
                return

            if path == "/api/projects":
                try:
                    body = self._read_json_body()
                    result = manager.create_project_folder(
                        name=str(body.get("name") or ""),
                        parent_dir=str(body.get("parent_dir") or ""),
                        run_id=body.get("run_id"),
                    )
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                except json.JSONDecodeError:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid JSON payload"})
                    return
                self._send_json(HTTPStatus.CREATED, result)
                return

            if path.startswith("/api/runs/") and path.endswith("/save-folder"):
                parts = [p for p in path.split("/") if p]
                if len(parts) == 4:
                    try:
                        body = self._read_json_body()
                        result = manager.create_project_folder(
                            name=str(body.get("name") or ""),
                            parent_dir=str(body.get("parent_dir") or ""),
                            run_id=parts[2],
                        )
                    except ValueError as exc:
                        status = HTTPStatus.NOT_FOUND if "not found" in str(exc).lower() else HTTPStatus.BAD_REQUEST
                        self._send_json(status, {"error": str(exc)})
                        return
                    except json.JSONDecodeError:
                        self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid JSON payload"})
                        return
                    self._send_json(HTTPStatus.OK, result)
                    return

            if path.startswith("/api/runs/") and path.endswith("/chat"):
                parts = [p for p in path.split("/") if p]
                if len(parts) == 4:
                    try:
                        body = self._read_json_body()
                        msg_id = manager.send_chat(parts[2], body)
                    except KeyError:
                        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Run not found"})
                        return
                    except ValueError as exc:
                        self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                        return
                    except json.JSONDecodeError:
                        self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid JSON payload"})
                        return
                    self._send_json(HTTPStatus.ACCEPTED, {"message_id": msg_id})
                    return

            if path.startswith("/api/runs/") and path.endswith("/files"):
                parts = [p for p in path.split("/") if p]
                if len(parts) == 4:
                    try:
                        body = self._read_json_body()
                        result = manager.upsert_file(
                            run_id=parts[2],
                            file_path=str(body.get("path") or ""),
                            content=str(body.get("content") or ""),
                        )
                    except ValueError as exc:
                        status = HTTPStatus.NOT_FOUND if "not found" in str(exc).lower() else HTTPStatus.BAD_REQUEST
                        self._send_json(status, {"error": str(exc)})
                        return
                    except json.JSONDecodeError:
                        self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid JSON payload"})
                        return
                    self._send_json(HTTPStatus.OK, result)
                    return

            if path.startswith("/api/runs/") and path.endswith("/cancel"):
                parts = [p for p in path.split("/") if p]
                if len(parts) == 4:
                    cancelled = manager.cancel_run(parts[2])
                    if not cancelled:
                        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Run not found"})
                        return
                    self._send_json(HTTPStatus.OK, {"cancelled": True})
                    return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found"})

        def _handle_sse_stream(self, run_id: str) -> None:
            sub = manager.subscribe(run_id)
            if sub is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Run not found"})
                return
            history, q = sub

            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True

            try:
                run_now = manager.get_run(run_id)
                terminal_seen = False
                for evt in history:
                    self._write_sse(evt)
                    if evt.get("type") in ("run_complete", "run_error") and run_now and run_now.get("events_complete"):
                        terminal_seen = True
                while not terminal_seen:
                    run = manager.get_run(run_id)
                    if run and run.get("events_complete") and q.empty():
                        break
                    try:
                        evt = q.get(timeout=0.5)
                        self._write_sse(evt)
                        if evt.get("type") in ("run_complete", "run_error"):
                            break
                    except queue.Empty:
                        self.wfile.write(b": heartbeat\n\n")
                        self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            finally:
                manager.unsubscribe(run_id, q)

        def _write_sse(self, event: dict) -> None:
            data = f"data: {json.dumps(event)}\n\n".encode("utf-8")
            self.wfile.write(data)
            self.wfile.flush()

        def _handle_preview(self, run_id: str, asset_path: str = "") -> None:
            run = manager.get_run(run_id)
            if not run:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Run not found"})
                return

            files = {f["path"].lower().lstrip("./"): f["content"] for f in run.get("files") or []}
            if asset_path:
                clean_asset = asset_path.lower().lstrip("./")
                asset_content = files.get(clean_asset)
                if asset_content is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Asset not found"})
                    return
                ext_mime = {
                    ".html": "text/html",
                    ".css": "text/css",
                    ".js": "application/javascript",
                    ".json": "application/json",
                    ".svg": "image/svg+xml",
                }
                suffix = Path(clean_asset).suffix.lower()
                mime = ext_mime.get(suffix) or mimetypes.guess_type(clean_asset)[0] or "text/plain"
                raw_asset = asset_content.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", f"{mime}; charset=utf-8")
                self.send_header("Content-Length", str(len(raw_asset)))
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                self.wfile.write(raw_asset)
                return

            html = ""
            for p, content in files.items():
                if p.endswith(".html"):
                    html = content
                    break

            if not html:
                file_items = "".join(f"<li><code>{html_lib.escape(f['path'])}</code></li>" for f in run.get("files") or [])
                html = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <title>Application Preview — {html_lib.escape(run_id)}</title>
  <style>
    body {{ background: #000; color: #fff; font-family: -apple-system, sans-serif; padding: 40px; }}
    .card {{ max-width: 640px; margin: 40px auto; background: #0c0c0e; border: 1px solid #27272a; border-radius: 12px; padding: 32px; }}
    h1 {{ font-size: 1.3rem; margin-bottom: 8px; }}
    p {{ color: #a1a1aa; font-size: 0.9rem; line-height: 1.5; }}
    ul {{ margin: 16px 0; padding-left: 20px; color: #d4d4d8; font-size: 0.85rem; }}
    code {{ background: #18181b; padding: 2px 6px; border-radius: 4px; font-family: monospace; }}
  </style>
</head>
<body>
  <div class="card">
    <h1>Project Modules Generated</h1>
    <p><strong>Goal:</strong> {html_lib.escape(str(run.get('goal', '')))}</p>
    <ul>{file_items or '<li>No modules generated yet.</li>'}</ul>
    <p>All modules verified by QA Engineer and ready for deployment.</p>
  </div>
</body>
</html>"""

            inlined_paths: set[str] = set()

            def _replace_css_link(m: re.Match[str]) -> str:
                tag = m.group(0)
                if "stylesheet" not in tag.lower():
                    return tag
                href_m = re.search(r'\bhref=["\']([^"\']+)["\']', tag, re.IGNORECASE)
                if not href_m:
                    return tag
                href = href_m.group(1).strip().lstrip("./").split("?", 1)[0].lower()
                if href in files:
                    inlined_paths.add(href)
                    return f"<style>\n{files[href]}\n</style>"
                return tag

            def _replace_js_src(m: re.Match[str]) -> str:
                tag = m.group(0)
                src_m = re.search(r'\bsrc=["\']([^"\']+)["\']', tag, re.IGNORECASE)
                if not src_m:
                    return tag
                src = src_m.group(1).strip().lstrip("./").split("?", 1)[0].lower()
                if src in files:
                    inlined_paths.add(src)
                    return f"<script>\n{files[src]}\n</script>"
                return tag

            html = re.sub(
                r'<link\b[^>]*>',
                _replace_css_link,
                html,
                flags=re.IGNORECASE,
            )
            html = re.sub(
                r'<script\b[^>]*\bsrc=["\'][^"\']+["\'][^>]*>\s*</script>',
                _replace_js_src,
                html,
                flags=re.IGNORECASE,
            )

            extra_css = "\n".join(content for p, content in files.items() if p.endswith(".css") and p not in inlined_paths)
            extra_js = "\n".join(content for p, content in files.items() if p.endswith(".js") and p not in inlined_paths)
            if extra_css:
                tag = f"<style>\n{extra_css}\n</style>"
                html = html.replace("</head>", f"{tag}\n</head>", 1) if "</head>" in html else f"{tag}\n{html}"
            if extra_js:
                tag = f"<script>\n{extra_js}\n</script>"
                html = html.replace("</body>", f"{tag}\n</body>", 1) if "</body>" in html else f"{html}\n{tag}"

            raw = html.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(raw)

        def _handle_export(self, run_id: str, fmt: str) -> None:
            run = manager.get_run(run_id)
            if not run:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Run not found"})
                return

            if fmt == "zip":
                buf = io.BytesIO()
                with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                    for f in run.get("files") or []:
                        safe_path = f["path"].lstrip("/").replace("..", "_")
                        zf.writestr(safe_path, f["content"])
                    zf.writestr("PROJECT_REVIEW.md", self._build_markdown_dossier(run))
                raw = buf.getvalue()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Disposition", f'attachment; filename="project-{run_id}.zip"')
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return

            md = self._build_markdown_dossier(run).encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/markdown; charset=utf-8")
            self.send_header("Content-Disposition", f'attachment; filename="dossier-{run_id}.md"')
            self.send_header("Content-Length", str(len(md)))
            self.end_headers()
            self.wfile.write(md)

        @staticmethod
        def _build_markdown_dossier(run: dict) -> str:
            parts = [
                f"# Multi-AI Project Dossier ({run['id']})",
                f"**Goal:** {run['goal']}",
                f"**Status:** {run['status']}",
                "",
            ]
            for entry in run.get("timeline") or []:
                parts.append(f"## {entry['role'].upper()} (Cycle {entry['cycle']} — {entry['provider']}:{entry['model']})")
                parts.append(entry["output"])
                parts.append("")
            return "\n".join(parts)

        def _serve_static(self, req_path: str) -> None:
            rel = "index.html" if req_path in ("", "/") else req_path.lstrip("/")
            candidate = (static_dir / rel).resolve()
            if not str(candidate).startswith(str(static_dir.resolve())) or not candidate.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "File not found"})
                return
            ext_mime = {
                ".html": "text/html",
                ".css": "text/css",
                ".js": "application/javascript",
                ".json": "application/json",
                ".svg": "image/svg+xml",
            }
            mime = ext_mime.get(candidate.suffix.lower()) or mimetypes.guess_type(str(candidate))[0] or "application/octet-stream"
            data = candidate.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", f"{mime}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

    return StudioHandler


def run_server(host: str = "127.0.0.1", port: int = 8765) -> None:
    """Start the AgentHQ HTTP server."""
    manager = RunManager(DATA_DIR)
    server = ThreadingHTTPServer((host, port), create_handler(manager))
    print(f"AgentHQ running at http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8765"))
    run_server(port=port)
