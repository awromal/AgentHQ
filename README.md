# Synapse Studio — Multi-AI Collaboration Orchestrator

A local web application where **four distinct AI models collaborate** in a live, observable software-engineering pipeline:

1. **Researcher AI** — Frames the problem, selects architecture, identifies risks, and writes acceptance criteria.
2. **Coder AI** — Implements modular files and unit tests from the Research Brief.
3. **QA Engineer AI** — Runs Python AST syntax verification, audits edge cases & test assertions, and produces a structured QA Matrix. If defects are found and Auto-Fix is enabled, it routes feedback back to **Coder AI** for a patch cycle.
4. **Project Reviewer AI** — Reviews the entire project end-to-end (goal, research, code iterations, and QA reports) and produces a scored Release Review.

## Supported Providers
- **Built-in Studio Simulator** (offline, free, zero API key required)
- **Google Gemini** (`generativelanguage.googleapis.com`)
- **OpenAI** (`api.openai.com`)
- **Anthropic Claude** (`api.anthropic.com`)
- **OpenRouter / Ollama / Any OpenAI-Compatible Endpoint**

## Running Locally
Requires **Python 3.10+** (zero third-party pip packages required):

```powershell
python server.py
```

Then open `http://127.0.0.1:8765` in your browser.

## Running Tests

```powershell
python -m unittest discover -s tests -v
```
