"""Prompt-driven interactive application builder for offline simulation mode."""

from __future__ import annotations

import html
import re
from typing import Any


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


def _detect_app_kind(goal: str) -> str:
    """Classify user prompt intent using explicit domain terms (no broad hijacking)."""
    low = goal.lower()
    checks = [
        ("snake", r"\bsnake\b"),
        ("tictactoe", r"\btic[\s-]*tac[\s-]*toe\b|\btictactoe\b"),
        ("memory", r"\bmemory\s*(game|match|cards?)\b|\bcard\s*match\b"),
        ("quiz", r"\b(quiz|trivia|flashcards?)\b"),
        ("pomodoro", r"\b(pomodoro|countdown|stopwatch|focus\s*timer|timer)\b"),
        ("weather", r"\b(weather|forecast|meteorology)\b"),
        ("expense", r"\b(expense|expenses|budget|spending|finance|tracker\s*money|invoice)\b"),
        ("habit", r"\b(habit|habits|streak|workout|fitness|routine)\b"),
        ("kanban", r"\b(kanban|trello|sprint\s*board)\b"),
        ("url_shortener", r"\b(url\s*shortener|shortener|short\s*link|link\s*shortener)\b"),
        ("password", r"\b(password\s*generator|passphrase|password\s*vault)\b"),
        ("converter", r"\b(unit\s*converter|currency\s*converter|converter)\b"),
        ("palette", r"\b(color\s*palette|palette\s*generator|gradient\s*generator|color\s*picker)\b"),
        ("music", r"\b(synth|synthesizer|piano|drum\s*pad|beat\s*maker|metronome|music\s*player)\b"),
        ("chat", r"\b(chat\s*app|messaging|chatbot|chat\s*ui|messenger)\b"),
        ("portfolio", r"\b(portfolio|landing\s*page|personal\s*site|agency\s*site|resume\s*site)\b"),
        ("notepad", r"\b(notepad|notes?\s*app|markdown\s*editor|scratchpad|journal)\b"),
        ("ecommerce", r"\b(e-?commerce|online\s*store|storefront|shopping\s*cart|checkout)\b"),
        ("todo", r"\b(todo|to-do|task\s*list|task\s*manager|checklist)\b"),
        ("calculator", r"\b(calculator|calc)\b"),
    ]
    for kind, pattern in checks:
        if re.search(pattern, low):
            return kind
    return "custom"


def _extract_title(goal: str) -> str:
    cleaned = re.sub(r"^(build|create|make|design|develop|generate)\s+(a|an|the|me)?\s*", "", goal.strip(), flags=re.I)
    cleaned = cleaned.strip(" .!?") or goal.strip() or "Custom Application"
    return cleaned[0].upper() + cleaned[1:]


def _base_head(title: str, extra_css: str = "") -> str:
    safe_title = _esc(title)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{safe_title}</title>
  <style>
    :root {{
      --bg: #F8F9FF;
      --surface: #FFFFFF;
      --surface-2: #EFF4FF;
      --primary: #004537;
      --primary-hover: #0F5E4D;
      --accent: #AAF1DA;
      --text: #0B1C30;
      --muted: #3F4945;
      --border: #BFC9C4;
      --danger: #BA1A1A;
      --danger-bg: #FFDAD6;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: var(--bg);
      color: var(--text);
      font-family: "Instrument Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      padding: 24px 18px;
      line-height: 1.5;
    }}
    .shell {{
      max-width: 880px;
      margin: 0 auto;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 22px;
      box-shadow: 0 2px 10px rgba(11, 28, 48, 0.05);
    }}
    header.top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
      border-bottom: 1px solid var(--border);
      padding-bottom: 14px;
      margin-bottom: 18px;
    }}
    h1 {{ font-size: 1.35rem; font-weight: 700; letter-spacing: -0.02em; }}
    .sub {{ font-size: 0.84rem; color: var(--muted); margin-top: 2px; }}
    .pill {{
      background: var(--accent);
      color: var(--primary);
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 0.75rem;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
    }}
    button {{
      background: var(--primary);
      color: #fff;
      border: none;
      border-radius: 8px;
      padding: 9px 14px;
      font-size: 0.85rem;
      font-weight: 600;
      cursor: pointer;
      transition: background 120ms ease, transform 100ms ease;
    }}
    button:hover {{ background: var(--primary-hover); }}
    button:active {{ transform: scale(0.98); }}
    button.ghost {{
      background: var(--surface-2);
      color: var(--text);
      border: 1px solid var(--border);
    }}
    button.ghost:hover {{ background: #DCE9FF; }}
    button.danger {{ background: var(--danger-bg); color: var(--danger); }}
    input, select, textarea {{
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 9px 12px;
      font-size: 0.88rem;
      color: var(--text);
      background: var(--surface);
      font-family: inherit;
    }}
    input:focus, select:focus, textarea:focus {{
      outline: none;
      border-color: var(--primary);
      box-shadow: 0 0 0 2px rgba(0, 69, 55, 0.14);
    }}
    .row {{ display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }}
    .grid-3 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin-bottom: 16px; }}
    .kpi {{ background: var(--surface-2); border: 1px solid #DBE5DF; border-radius: 10px; padding: 12px 14px; }}
    .kpi-label {{ font-size: 0.72rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; font-weight: 600; }}
    .kpi-val {{ font-size: 1.35rem; font-weight: 700; font-variant-numeric: tabular-nums; margin-top: 2px; }}
    {extra_css}
  </style>
</head>"""


def _build_pomodoro_html(title: str, cycle: int) -> str:
    return _base_head(
        title,
        """
        .timer-face { text-align: center; padding: 26px 16px; background: var(--surface-2); border-radius: 12px; margin-bottom: 16px; }
        .clock { font-size: 3.6rem; font-weight: 800; font-variant-numeric: tabular-nums; letter-spacing: -0.03em; color: var(--primary); }
        .modes { display: flex; justify-content: center; gap: 8px; margin-bottom: 14px; flex-wrap: wrap; }
        .modes button.active { background: var(--primary); color: #fff; }
        .bar-wrap { height: 8px; background: #DBE5DF; border-radius: 999px; overflow: hidden; margin-top: 14px; }
        .bar { height: 100%; background: var(--primary); width: 100%; transition: width 250ms linear; }
        .log { margin-top: 16px; display: flex; flex-direction: column; gap: 6px; }
        .log-item { font-size: 0.84rem; padding: 8px 12px; border: 1px solid #DBE5DF; border-radius: 8px; display: flex; justify-content: space-between; }
        """,
    ) + f"""
<body>
  <div class="shell" style="max-width:560px">
    <header class="top">
      <div><h1>{_esc(title)}</h1><p class="sub">Focus &amp; interval timer · Cycle {cycle}</p></div>
      <span class="pill" id="sessionPill">0 sessions</span>
    </header>
    <div class="modes">
      <button type="button" class="active" data-mins="25" data-label="Focus">Focus (25m)</button>
      <button type="button" class="ghost" data-mins="5" data-label="Short Break">Short Break (5m)</button>
      <button type="button" class="ghost" data-mins="15" data-label="Long Break">Long Break (15m)</button>
    </div>
    <div class="timer-face">
      <div id="modeName" class="sub" style="font-weight:600">Focus Session</div>
      <div id="clock" class="clock">25:00</div>
      <div class="bar-wrap"><div id="bar" class="bar"></div></div>
    </div>
    <div class="row" style="justify-content:center">
      <button type="button" id="startBtn">Start</button>
      <button type="button" id="resetBtn" class="ghost">Reset</button>
      <button type="button" id="completeBtn" class="ghost">Log Session</button>
    </div>
    <div class="log" id="log"></div>
  </div>
  <script>
    let totalSec = 25 * 60, leftSec = 25 * 60, mode = "Focus", timer = null, sessions = 0;
    const clock = document.getElementById("clock"), bar = document.getElementById("bar");
    const render = () => {{
      const m = String(Math.floor(leftSec / 60)).padStart(2, "0");
      const s = String(leftSec % 60).padStart(2, "0");
      clock.textContent = `${{m}}:${{s}}`;
      bar.style.width = `${{(leftSec / totalSec) * 100}}%`;
    }};
    const stop = () => {{ clearInterval(timer); timer = null; document.getElementById("startBtn").textContent = "Start"; }};
    document.querySelectorAll(".modes button").forEach(btn => btn.addEventListener("click", () => {{
      stop();
      document.querySelectorAll(".modes button").forEach(b => {{ b.className = "ghost"; }});
      btn.className = "active";
      mode = btn.dataset.label;
      totalSec = Number(btn.dataset.mins) * 60;
      leftSec = totalSec;
      document.getElementById("modeName").textContent = `${{mode}} Session`;
      render();
    }}));
    document.getElementById("startBtn").addEventListener("click", () => {{
      if (timer) {{ stop(); return; }}
      document.getElementById("startBtn").textContent = "Pause";
      timer = setInterval(() => {{
        if (leftSec > 0) {{ leftSec--; render(); }}
        else {{ stop(); logSession(); }}
      }}, 1000);
    }});
    document.getElementById("resetBtn").addEventListener("click", () => {{ stop(); leftSec = totalSec; render(); }});
    function logSession() {{
      sessions++;
      document.getElementById("sessionPill").textContent = `${{sessions}} session${{sessions === 1 ? "" : "s"}}`;
      const item = document.createElement("div");
      item.className = "log-item";
      item.innerHTML = `<span>Completed ${{mode}}</span><span>${{new Date().toLocaleTimeString([], {{hour:'2-digit', minute:'2-digit'}})}}</span>`;
      document.getElementById("log").prepend(item);
    }}
    document.getElementById("completeBtn").addEventListener("click", logSession);
    render();
  </script>
</body>
</html>"""


def _build_snake_html(title: str, cycle: int) -> str:
    return _base_head(
        title,
        """
        .board-wrap { display: flex; flex-direction: column; align-items: center; gap: 14px; }
        canvas { background: #0B1C30; border-radius: 10px; border: 2px solid var(--primary); max-width: 100%; }
        .dpad { display: grid; grid-template-columns: repeat(3, 44px); gap: 6px; }
        .dpad button { padding: 8px 0; }
        """,
    ) + f"""
<body>
  <div class="shell" style="max-width:540px">
    <header class="top">
      <div><h1>{_esc(title)}</h1><p class="sub">Use arrow keys, WASD, or controls below · Cycle {cycle}</p></div>
      <div class="row"><span class="pill" id="scorePill">Score: 0</span><span class="pill" id="bestPill">Best: 0</span></div>
    </header>
    <div class="board-wrap">
      <canvas id="game" width="360" height="360"></canvas>
      <div class="row">
        <button type="button" id="restartBtn">New Game</button>
        <button type="button" id="pauseBtn" class="ghost">Pause</button>
      </div>
      <div class="dpad">
        <div></div><button type="button" class="ghost" data-dir="0,-1">▲</button><div></div>
        <button type="button" class="ghost" data-dir="-1,0">◀</button>
        <button type="button" class="ghost" data-dir="0,1">▼</button>
        <button type="button" class="ghost" data-dir="1,0">▶</button>
      </div>
    </div>
  </div>
  <script>
    const cvs = document.getElementById("game"), ctx = cvs.getContext("2d"), size = 18, cells = 20;
    let snake, dir, nextDir, food, score = 0, best = 0, paused = false;
    const randCell = () => Math.floor(Math.random() * cells);
    function init() {{
      snake = [{{x:10,y:10}}, {{x:9,y:10}}, {{x:8,y:10}}];
      dir = {{x:1,y:0}}; nextDir = {{x:1,y:0}}; score = 0; paused = false;
      food = {{x: randCell(), y: randCell()}};
      document.getElementById("scorePill").textContent = "Score: 0";
      document.getElementById("pauseBtn").textContent = "Pause";
    }}
    function setDir(x, y) {{
      if (dir.x === -x && dir.y === -y) return;
      nextDir = {{x, y}};
    }}
    document.addEventListener("keydown", e => {{
      const map = {{ ArrowUp:[0,-1], w:[0,-1], ArrowDown:[0,1], s:[0,1], ArrowLeft:[-1,0], a:[-1,0], ArrowRight:[1,0], d:[1,0] }};
      if (map[e.key]) {{ e.preventDefault(); setDir(...map[e.key]); }}
    }});
    document.querySelectorAll(".dpad button").forEach(b => b.addEventListener("click", () => setDir(...b.dataset.dir.split(",").map(Number))));
    document.getElementById("restartBtn").addEventListener("click", init);
    document.getElementById("pauseBtn").addEventListener("click", () => {{
      paused = !paused;
      document.getElementById("pauseBtn").textContent = paused ? "Resume" : "Pause";
    }});
    function tick() {{
      if (!paused) {{
        dir = nextDir;
        const head = {{x: (snake[0].x + dir.x + cells) % cells, y: (snake[0].y + dir.y + cells) % cells}};
        if (snake.some(s => s.x === head.x && s.y === head.y)) {{ init(); return; }}
        snake.unshift(head);
        if (head.x === food.x && head.y === food.y) {{
          score += 10; best = Math.max(best, score);
          document.getElementById("scorePill").textContent = `Score: ${{score}}`;
          document.getElementById("bestPill").textContent = `Best: ${{best}}`;
          food = {{x: randCell(), y: randCell()}};
        }} else snake.pop();
      }}
      ctx.fillStyle = "#0B1C30"; ctx.fillRect(0, 0, cvs.width, cvs.height);
      ctx.fillStyle = "#AAF1DA"; ctx.fillRect(food.x*size+2, food.y*size+2, size-4, size-4);
      snake.forEach((s, i) => {{
        ctx.fillStyle = i === 0 ? "#FFFFFF" : "#34D399";
        ctx.fillRect(s.x*size+1, s.y*size+1, size-2, size-2);
      }});
    }}
    init();
    setInterval(tick, 120);
  </script>
</body>
</html>"""


def _build_tictactoe_html(title: str, cycle: int) -> str:
    return _base_head(
        title,
        """
        .ttt { display: grid; grid-template-columns: repeat(3, 96px); gap: 8px; justify-content: center; margin: 18px 0; }
        .cell { height: 96px; font-size: 2rem; font-weight: 800; background: var(--surface-2); color: var(--primary); border: 1px solid var(--border); border-radius: 10px; }
        .cell.win { background: var(--accent); border-color: var(--primary); }
        """,
    ) + f"""
<body>
  <div class="shell" style="max-width:480px; text-align:center">
    <header class="top" style="text-align:left">
      <div><h1>{_esc(title)}</h1><p class="sub" id="status">Player X's turn · Cycle {cycle}</p></div>
      <span class="pill" id="score">X 0 : 0 O</span>
    </header>
    <div class="row" style="justify-content:center">
      <button type="button" id="modeBtn" class="ghost">Mode: vs AI</button>
      <button type="button" id="resetBtn">New Round</button>
    </div>
    <div class="ttt" id="board"></div>
  </div>
  <script>
    const wins = [[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
    let grid = Array(9).fill(""), turn = "X", over = false, vsAi = true, sx = 0, so = 0;
    const boardEl = document.getElementById("board"), statusEl = document.getElementById("status");
    const checkWin = g => wins.find(([a,b,c]) => g[a] && g[a] === g[b] && g[a] === g[c]);
    function draw(winLine = []) {{
      boardEl.innerHTML = grid.map((v, i) => `<button type="button" class="cell ${{winLine.includes(i) ? "win" : ""}}" onclick="play(${{i}})">${{v}}</button>`).join("");
      document.getElementById("score").textContent = `X ${{sx}} : ${{so}} O`;
    }}
    window.play = i => {{
      if (over || grid[i]) return;
      grid[i] = turn;
      const w = checkWin(grid);
      if (w) {{ over = true; if (turn === "X") sx++; else so++; statusEl.textContent = `Player ${{turn}} wins!`; draw(w); return; }}
      if (grid.every(Boolean)) {{ over = true; statusEl.textContent = "Draw!"; draw(); return; }}
      turn = turn === "X" ? "O" : "X";
      statusEl.textContent = `Player ${{turn}}'s turn`;
      draw();
      if (vsAi && turn === "O" && !over) {{
        setTimeout(() => {{
          const empty = grid.map((v, idx) => v ? -1 : idx).filter(idx => idx >= 0);
          if (empty.length) play(empty[Math.floor(Math.random() * empty.length)]);
        }}, 220);
      }}
    }};
    document.getElementById("resetBtn").addEventListener("click", () => {{ grid = Array(9).fill(""); turn = "X"; over = false; statusEl.textContent = "Player X's turn"; draw(); }});
    document.getElementById("modeBtn").addEventListener("click", e => {{ vsAi = !vsAi; e.target.textContent = `Mode: ${{vsAi ? "vs AI" : "2 Players"}}`; }});
    draw();
  </script>
</body>
</html>"""


def _build_expense_html(title: str, cycle: int) -> str:
    return _base_head(
        title,
        """
        .tx { display: flex; justify-content: space-between; align-items: center; padding: 10px 12px; border: 1px solid #DBE5DF; border-radius: 8px; margin-bottom: 8px; }
        .neg { color: var(--danger); font-weight: 700; font-variant-numeric: tabular-nums; }
        .pos { color: var(--primary); font-weight: 700; font-variant-numeric: tabular-nums; }
        """,
    ) + f"""
<body>
  <div class="shell">
    <header class="top">
      <div><h1>{_esc(title)}</h1><p class="sub">Real-time ledger &amp; category tracking · Cycle {cycle}</p></div>
      <span class="pill" id="countPill">3 entries</span>
    </header>
    <div class="grid-3">
      <div class="kpi"><div class="kpi-label">Net Balance</div><div class="kpi-val" id="balVal">$0.00</div></div>
      <div class="kpi"><div class="kpi-label">Income</div><div class="kpi-val" id="incVal">$0.00</div></div>
      <div class="kpi"><div class="kpi-label">Expenses</div><div class="kpi-val" id="expVal">$0.00</div></div>
    </div>
    <form id="txForm" class="row" style="margin-bottom:16px">
      <input id="desc" type="text" placeholder="Description (e.g. Cloud Hosting)…" style="flex:2; min-width:180px" required />
      <input id="amt" type="number" step="0.01" placeholder="Amount" style="width:120px" required />
      <select id="kind"><option value="expense">Expense</option><option value="income">Income</option></select>
      <select id="cat"><option>Operations</option><option>Groceries</option><option>Software</option><option>Salary</option></select>
      <button type="submit">Add Entry</button>
    </form>
    <div id="txList"></div>
  </div>
  <script>
    let items = [
      {{ id: 1, desc: "Monthly Client Retainer", amt: 2400, kind: "income", cat: "Salary" }},
      {{ id: 2, desc: "Cloud Infrastructure", amt: 145.5, kind: "expense", cat: "Software" }},
      {{ id: 3, desc: "Team Lunch", amt: 62.25, kind: "expense", cat: "Operations" }},
    ];
    const fmt = n => "$" + n.toFixed(2);
    function render() {{
      const inc = items.filter(i => i.kind === "income").reduce((a, b) => a + b.amt, 0);
      const exp = items.filter(i => i.kind === "expense").reduce((a, b) => a + b.amt, 0);
      document.getElementById("balVal").textContent = fmt(inc - exp);
      document.getElementById("incVal").textContent = fmt(inc);
      document.getElementById("expVal").textContent = fmt(exp);
      document.getElementById("countPill").textContent = `${{items.length}} entries`;
      document.getElementById("txList").innerHTML = items.map(i => `
        <div class="tx">
          <div><strong>${{i.desc.replace(/</g,"&lt;")}}</strong><div class="sub">${{i.cat}} · ${{i.kind}}</div></div>
          <div class="row">
            <span class="${{i.kind === "income" ? "pos" : "neg"}}">${{i.kind === "income" ? "+" : "-"}}${{fmt(i.amt)}}</span>
            <button type="button" class="danger" onclick="delTx(${{i.id}})">✕</button>
          </div>
        </div>`).join("");
    }}
    window.delTx = id => {{ items = items.filter(i => i.id !== id); render(); }};
    document.getElementById("txForm").addEventListener("submit", e => {{
      e.preventDefault();
      const desc = document.getElementById("desc").value.trim(), amt = parseFloat(document.getElementById("amt").value);
      if (!desc || !(amt > 0)) return;
      items.unshift({{ id: Date.now(), desc, amt, kind: document.getElementById("kind").value, cat: document.getElementById("cat").value }});
      e.target.reset();
      render();
    }});
    render();
  </script>
</body>
</html>"""


def _build_weather_html(title: str, cycle: int) -> str:
    return _base_head(
        title,
        """
        .hero-wx { background: linear-gradient(135deg, #004537, #0F5E4D); color: #fff; border-radius: 12px; padding: 20px; display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; flex-wrap: wrap; gap: 12px; }
        .temp-big { font-size: 2.8rem; font-weight: 800; font-variant-numeric: tabular-nums; }
        .days { display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: 10px; }
        .day { background: var(--surface-2); border: 1px solid #DBE5DF; border-radius: 10px; padding: 12px; text-align: center; }
        """,
    ) + f"""
<body>
  <div class="shell">
    <header class="top">
      <div><h1>{_esc(title)}</h1><p class="sub">Interactive multi-city forecast · Cycle {cycle}</p></div>
      <div class="row">
        <select id="citySelect">
          <option value="sf">San Francisco</option>
          <option value="nyc">New York</option>
          <option value="ldn">London</option>
          <option value="tok">Tokyo</option>
        </select>
        <button type="button" id="unitBtn" class="ghost">°C / °F</button>
      </div>
    </header>
    <div class="hero-wx">
      <div><h2 id="cityName" style="font-size:1.3rem">San Francisco</h2><p id="condText" style="opacity:.85">Partly Cloudy · UV 5</p></div>
      <div class="temp-big" id="tempMain">18°C</div>
    </div>
    <div class="grid-3">
      <div class="kpi"><div class="kpi-label">Humidity</div><div class="kpi-val" id="humVal">64%</div></div>
      <div class="kpi"><div class="kpi-label">Wind</div><div class="kpi-val" id="windVal">18 km/h</div></div>
      <div class="kpi"><div class="kpi-label">Visibility</div><div class="kpi-val">16 km</div></div>
    </div>
    <div class="days" id="days"></div>
  </div>
  <script>
    const data = {{
      sf: {{ name:"San Francisco", c:18, cond:"Partly Cloudy · Coastal Breeze", hum:"64%", wind:"18 km/h", f:[["Mon","☀",19],["Tue","⛅",18],["Wed","☁",16],["Thu","☀",20],["Fri","☀",21]] }},
      nyc: {{ name:"New York", c:22, cond:"Clear Sky · Low Humidity", hum:"48%", wind:"12 km/h", f:[["Mon","☀",22],["Tue","☀",24],["Wed","🌧",19],["Thu","⛅",21],["Fri","☀",23]] }},
      ldn: {{ name:"London", c:15, cond:"Light Showers · Mild", hum:"78%", wind:"21 km/h", f:[["Mon","🌧",15],["Tue","☁",14],["Wed","⛅",16],["Thu","☀",18],["Fri","⛅",17]] }},
      tok: {{ name:"Tokyo", c:25, cond:"Sunny · Warm Evening", hum:"55%", wind:"10 km/h", f:[["Mon","☀",25],["Tue","☀",26],["Wed","⛅",24],["Thu","🌧",21],["Fri","☀",25]] }},
    }};
    let useF = false;
    const fmtT = c => useF ? `${{Math.round(c * 9/5 + 32)}}°F` : `${{c}}°C`;
    function render() {{
      const d = data[document.getElementById("citySelect").value];
      document.getElementById("cityName").textContent = d.name;
      document.getElementById("condText").textContent = d.cond;
      document.getElementById("tempMain").textContent = fmtT(d.c);
      document.getElementById("humVal").textContent = d.hum;
      document.getElementById("windVal").textContent = d.wind;
      document.getElementById("days").innerHTML = d.f.map(([day, icon, t]) => `
        <div class="day"><div class="sub" style="font-weight:600">${{day}}</div><div style="font-size:1.6rem;margin:6px 0">${{icon}}</div><strong>${{fmtT(t)}}</strong></div>`).join("");
    }}
    document.getElementById("citySelect").addEventListener("change", render);
    document.getElementById("unitBtn").addEventListener("click", () => {{ useF = !useF; render(); }});
    render();
  </script>
</body>
</html>"""


def _build_url_shortener_html(title: str, cycle: int) -> str:
    return _base_head(
        title,
        """
        .link-row { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 11px 12px; border: 1px solid #DBE5DF; border-radius: 8px; margin-bottom: 8px; flex-wrap: wrap; }
        .code { font-family: "Source Code Pro", monospace; color: var(--primary); font-weight: 700; }
        """,
    ) + f"""
<body>
  <div class="shell">
    <header class="top">
      <div><h1>{_esc(title)}</h1><p class="sub">Token-bucket rate limiting &amp; click telemetry · Cycle {cycle}</p></div>
      <span class="pill" id="tokensPill">Rate tokens: 5 / 5</span>
    </header>
    <form id="shortForm" class="row" style="margin-bottom:16px">
      <input id="longUrl" type="url" placeholder="https://example.com/very/long/path" style="flex:2; min-width:220px" required />
      <input id="alias" type="text" placeholder="Optional alias (e.g. docs)" style="width:180px" />
      <button type="submit">Shorten URL</button>
    </form>
    <p id="err" class="sub" style="color:var(--danger); margin-bottom:10px; min-height:18px"></p>
    <div id="linksList"></div>
  </div>
  <script>
    let tokens = 5, links = [{{ code: "hq-docs", url: "https://agenthq.local/architecture/spec", clicks: 14 }}];
    setInterval(() => {{ if (tokens < 5) {{ tokens++; updateTokens(); }} }}, 4000);
    function updateTokens() {{ document.getElementById("tokensPill").textContent = `Rate tokens: ${{tokens}} / 5`; }}
    function render() {{
      document.getElementById("linksList").innerHTML = links.map((l, i) => `
        <div class="link-row">
          <div style="min-width:0; flex:1">
            <div class="code">short.ly/${{l.code}}</div>
            <div class="sub" style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap">${{l.url.replace(/</g,"&lt;")}}</div>
          </div>
          <div class="row">
            <span class="pill">${{l.clicks}} clicks</span>
            <button type="button" class="ghost" onclick="hit(${{i}})">Simulate Click</button>
          </div>
        </div>`).join("");
    }}
    window.hit = i => {{ links[i].clicks++; render(); }};
    document.getElementById("shortForm").addEventListener("submit", e => {{
      e.preventDefault();
      const err = document.getElementById("err"); err.textContent = "";
      if (tokens <= 0) {{ err.textContent = "Rate limit reached (token bucket empty). Wait a moment."; return; }}
      const url = document.getElementById("longUrl").value.trim();
      const alias = document.getElementById("alias").value.trim().replace(/[^a-zA-Z0-9_-]/g, "") || Math.random().toString(36).slice(2, 8);
      if (links.some(l => l.code === alias)) {{ err.textContent = "Alias already exists."; return; }}
      tokens--; updateTokens();
      links.unshift({{ code: alias, url, clicks: 0 }});
      e.target.reset();
      render();
    }});
    render();
  </script>
</body>
</html>"""


def _build_quiz_html(title: str, cycle: int) -> str:
    return _base_head(
        title,
        """
        .opt { display: block; width: 100%; text-align: left; margin-top: 8px; }
        .opt.correct { background: #D1FAE5; color: #064E3B; border-color: #0D6E4E; }
        .opt.wrong { background: var(--danger-bg); color: var(--danger); border-color: var(--danger); }
        """,
    ) + f"""
<body>
  <div class="shell" style="max-width:600px">
    <header class="top">
      <div><h1>{_esc(title)}</h1><p class="sub">Interactive knowledge check · Cycle {cycle}</p></div>
      <span class="pill" id="qScore">Score: 0 / 0</span>
    </header>
    <div id="quizArea"></div>
  </div>
  <script>
    const qs = [
      {{ q: "Which CSS property keeps animations on the GPU compositor thread?", opts: ["transform & opacity", "width & height", "margin & top"], a: 0 }},
      {{ q: "What native HTML element provides built-in top-layer modal focus containment?", opts: ["<div role='modal'>", "<dialog>", "<section>"], a: 1 }},
      {{ q: "Which media query respects vestibular motion sensitivity?", opts: ["prefers-contrast", "prefers-reduced-motion", "prefers-color-scheme"], a: 1 }},
    ];
    let idx = 0, score = 0, answered = false;
    function render() {{
      document.getElementById("qScore").textContent = `Score: ${{score}} / ${{qs.length}}`;
      const area = document.getElementById("quizArea");
      if (idx >= qs.length) {{
        area.innerHTML = `<div class="kpi" style="text-align:center"><h2>Completed!</h2><p class="sub" style="margin:8px 0">Final Score: ${{score}} / ${{qs.length}}</p><button type="button" onclick="restart()">Play Again</button></div>`;
        return;
      }}
      const cur = qs[idx]; answered = false;
      area.innerHTML = `<div class="sub">Question ${{idx+1}} of ${{qs.length}}</div><h2 style="margin:6px 0 10px; font-size:1.1rem">${{cur.q}}</h2>` +
        cur.opts.map((o, i) => `<button type="button" class="ghost opt" onclick="pick(${{i}}, this)">${{o}}</button>`).join("");
    }}
    window.pick = (i, btn) => {{
      if (answered) return; answered = true;
      const cur = qs[idx];
      if (i === cur.a) {{ score++; btn.classList.add("correct"); }}
      else btn.classList.add("wrong");
      setTimeout(() => {{ idx++; render(); }}, 650);
    }};
    window.restart = () => {{ idx = 0; score = 0; render(); }};
    render();
  </script>
</body>
</html>"""


def _build_password_html(title: str, cycle: int) -> str:
    return _base_head(
        title,
        """
        .pw-box { background: #213145; color: #EAF1FF; font-family: "Source Code Pro", monospace; font-size: 1.2rem; padding: 16px; border-radius: 10px; display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 16px; word-break: break-all; }
        """,
    ) + f"""
<body>
  <div class="shell" style="max-width:560px">
    <header class="top">
      <div><h1>{_esc(title)}</h1><p class="sub">Client-side crypto.getRandomValues generator · Cycle {cycle}</p></div>
      <span class="pill" id="strPill">Strong</span>
    </header>
    <div class="pw-box"><span id="pwText"></span><button type="button" id="copyBtn">Copy</button></div>
    <div class="row" style="margin-bottom:14px">
      <label style="flex:1">Length: <strong id="lenVal">16</strong><br><input id="len" type="range" min="8" max="40" value="16" style="width:100%" /></label>
    </div>
    <div class="row" style="margin-bottom:16px">
      <label><input type="checkbox" id="upper" checked /> Uppercase</label>
      <label><input type="checkbox" id="nums" checked /> Numbers</label>
      <label><input type="checkbox" id="syms" checked /> Symbols</label>
    </div>
    <button type="button" id="genBtn">Regenerate Password</button>
  </div>
  <script>
    function generate() {{
      const len = Number(document.getElementById("len").value);
      document.getElementById("lenVal").textContent = len;
      let chars = "abcdefghijklmnopqrstuvwxyz";
      if (document.getElementById("upper").checked) chars += "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
      if (document.getElementById("nums").checked) chars += "0123456789";
      if (document.getElementById("syms").checked) chars += "!@#$%^&*()-_=+";
      const arr = new Uint32Array(len);
      crypto.getRandomValues(arr);
      const pw = Array.from(arr, x => chars[x % chars.length]).join("");
      document.getElementById("pwText").textContent = pw;
      document.getElementById("strPill").textContent = len >= 16 ? "Very Strong" : len >= 12 ? "Strong" : "Moderate";
    }}
    document.getElementById("genBtn").addEventListener("click", generate);
    document.getElementById("len").addEventListener("input", generate);
    ["upper","nums","syms"].forEach(id => document.getElementById(id).addEventListener("change", generate));
    document.getElementById("copyBtn").addEventListener("click", async () => {{
      await navigator.clipboard.writeText(document.getElementById("pwText").textContent);
      document.getElementById("copyBtn").textContent = "Copied!";
      setTimeout(() => document.getElementById("copyBtn").textContent = "Copy", 1200);
    }});
    generate();
  </script>
</body>
</html>"""


def _build_habit_html(title: str, cycle: int) -> str:
    return _base_head(
        title,
        """
        .habit { display: flex; justify-content: space-between; align-items: center; padding: 12px; border: 1px solid #DBE5DF; border-radius: 10px; margin-bottom: 8px; gap: 10px; flex-wrap: wrap; }
        .days-row { display: flex; gap: 6px; }
        .d-btn { width: 32px; height: 32px; padding: 0; border-radius: 6px; font-size: 0.75rem; }
        .d-btn.on { background: var(--primary); color: #fff; }
        """,
    ) + f"""
<body>
  <div class="shell">
    <header class="top">
      <div><h1>{_esc(title)}</h1><p class="sub">7-day consistency &amp; streak tracker · Cycle {cycle}</p></div>
      <span class="pill" id="ratePill">0% weekly</span>
    </header>
    <form id="habitForm" class="row" style="margin-bottom:16px">
      <input id="habitInput" type="text" placeholder="Add a daily habit (e.g. Read 20 pages)…" style="flex:1" required />
      <button type="submit">+ Add Habit</button>
    </form>
    <div id="habitList"></div>
  </div>
  <script>
    const days = ["M","T","W","T","F","S","S"];
    let habits = [
      {{ id: 1, name: "Deep Work (90m)", log: [1,1,1,0,1,0,0] }},
      {{ id: 2, name: "Hydration (2L)", log: [1,1,1,1,1,0,0] }},
    ];
    function render() {{
      const total = habits.length * 7 || 1;
      const done = habits.reduce((a, h) => a + h.log.filter(Boolean).length, 0);
      document.getElementById("ratePill").textContent = `${{Math.round((done / total) * 100)}}% weekly`;
      document.getElementById("habitList").innerHTML = habits.map(h => `
        <div class="habit">
          <strong>${{h.name.replace(/</g,"&lt;")}}</strong>
          <div class="days-row">${{h.log.map((v, di) => `<button type="button" class="d-btn ${{v ? "on" : "ghost"}}" onclick="tog(${{h.id}}, ${{di}})">${{days[di]}}</button>`).join("")}}</div>
        </div>`).join("");
    }}
    window.tog = (id, di) => {{ const h = habits.find(x => x.id === id); if (h) h.log[di] = h.log[di] ? 0 : 1; render(); }};
    document.getElementById("habitForm").addEventListener("submit", e => {{
      e.preventDefault();
      const val = document.getElementById("habitInput").value.trim();
      if (!val) return;
      habits.push({{ id: Date.now(), name: val, log: [0,0,0,0,0,0,0] }});
      e.target.reset(); render();
    }});
    render();
  </script>
</body>
</html>"""


def _build_kanban_html(title: str, cycle: int) -> str:
    return _base_head(
        title,
        """
        .cols { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }
        .col { background: var(--surface-2); border: 1px solid #DBE5DF; border-radius: 10px; padding: 12px; }
        .col h2 { font-size: 0.9rem; margin-bottom: 10px; display: flex; justify-content: space-between; }
        .kcard { background: #fff; border: 1px solid var(--border); border-radius: 8px; padding: 10px; margin-bottom: 8px; }
        """,
    ) + f"""
<body>
  <div class="shell">
    <header class="top">
      <div><h1>{_esc(title)}</h1><p class="sub">WIP-aware workflow columns · Cycle {cycle}</p></div>
      <span class="pill" id="wipPill">WIP Limit: 4 / col</span>
    </header>
    <form id="kForm" class="row" style="margin-bottom:16px">
      <input id="kInput" type="text" placeholder="Add board card…" style="flex:1" required />
      <button type="submit">Add Card</button>
    </form>
    <div class="cols" id="cols"></div>
  </div>
  <script>
    const statuses = ["To Do", "In Progress", "Done"];
    let cards = [
      {{ id: 1, title: "Design domain schema", status: 0 }},
      {{ id: 2, title: "Implement state engine", status: 1 }},
      {{ id: 3, title: "Verify edge-case tests", status: 2 }},
    ];
    function render() {{
      document.getElementById("cols").innerHTML = statuses.map((s, si) => {{
        const list = cards.filter(c => c.status === si);
        return `<div class="col"><h2><span>${{s}}</span><span>${{list.length}}/4</span></h2>` +
          list.map(c => `<div class="kcard"><div style="font-weight:600;margin-bottom:8px">${{c.title.replace(/</g,"&lt;")}}</div><div class="row">` +
            (si > 0 ? `<button type="button" class="ghost" style="padding:4px 8px;font-size:12px" onclick="mv(${{c.id}}, -1)">◀</button>` : "") +
            (si < 2 ? `<button type="button" class="ghost" style="padding:4px 8px;font-size:12px" onclick="mv(${{c.id}}, 1)">▶</button>` : "") +
            `</div></div>`).join("") + `</div>`;
      }}).join("");
    }}
    window.mv = (id, d) => {{
      const c = cards.find(x => x.id === id);
      if (!c) return;
      const nxt = c.status + d;
      if (nxt >= 0 && nxt <= 2 && cards.filter(x => x.status === nxt).length < 4) {{ c.status = nxt; render(); }}
    }};
    document.getElementById("kForm").addEventListener("submit", e => {{
      e.preventDefault();
      const t = document.getElementById("kInput").value.trim();
      if (!t) return;
      cards.push({{ id: Date.now(), title: t, status: 0 }});
      e.target.reset(); render();
    }});
    render();
  </script>
</body>
</html>"""


def _build_chat_html(title: str, cycle: int) -> str:
    return _base_head(
        title,
        """
        .feed { height: 320px; overflow-y: auto; background: var(--surface-2); border: 1px solid #DBE5DF; border-radius: 10px; padding: 14px; display: flex; flex-direction: column; gap: 10px; margin-bottom: 12px; }
        .msg { max-width: 78%; padding: 9px 13px; border-radius: 10px; font-size: 0.9rem; }
        .me { align-self: flex-end; background: var(--primary); color: #fff; }
        .bot { align-self: flex-start; background: #fff; border: 1px solid var(--border); }
        """,
    ) + f"""
<body>
  <div class="shell" style="max-width:640px">
    <header class="top">
      <div><h1>{_esc(title)}</h1><p class="sub">Interactive conversation interface · Cycle {cycle}</p></div>
      <span class="pill">Online</span>
    </header>
    <div class="feed" id="feed">
      <div class="msg bot">Hello! This chat workspace was built for: <strong>{_esc(title)}</strong>. Send a message below.</div>
    </div>
    <form id="chatForm" class="row">
      <input id="chatIn" type="text" placeholder="Write a message…" style="flex:1" required />
      <button type="submit">Send</button>
    </form>
  </div>
  <script>
    const feed = document.getElementById("feed");
    document.getElementById("chatForm").addEventListener("submit", e => {{
      e.preventDefault();
      const inp = document.getElementById("chatIn"), txt = inp.value.trim();
      if (!txt) return;
      const u = document.createElement("div"); u.className = "msg me"; u.textContent = txt; feed.appendChild(u);
      inp.value = ""; feed.scrollTop = feed.scrollHeight;
      setTimeout(() => {{
        const b = document.createElement("div"); b.className = "msg bot";
        b.textContent = `Echo response for "${{txt}}"`;
        feed.appendChild(b); feed.scrollTop = feed.scrollHeight;
      }}, 260);
    }});
  </script>
</body>
</html>"""


def _build_portfolio_html(title: str, goal: str, cycle: int) -> str:
    return _base_head(
        title,
        """
        .hero-card { background: linear-gradient(135deg, #F3FFF9, #EFF4FF); border: 1px solid #BFC9C4; border-radius: 12px; padding: 24px; margin-bottom: 18px; }
        .work-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }
        .work { border: 1px solid #DBE5DF; border-radius: 10px; padding: 14px; background: #fff; }
        """,
    ) + f"""
<body>
  <div class="shell">
    <header class="top">
      <div><h1>{_esc(title)}</h1><p class="sub">Responsive showcase · Cycle {cycle}</p></div>
      <button type="button" id="contactBtn">Get in Touch</button>
    </header>
    <section class="hero-card">
      <h2 style="font-size:1.5rem; margin-bottom:6px">{_esc(title)}</h2>
      <p class="sub" style="font-size:0.95rem">{_esc(goal)}</p>
    </section>
    <div class="row" style="margin-bottom:12px">
      <button type="button" class="ghost fbtn" data-cat="all">All Work</button>
      <button type="button" class="ghost fbtn" data-cat="web">Web</button>
      <button type="button" class="ghost fbtn" data-cat="design">Design</button>
    </div>
    <div class="work-grid" id="workGrid"></div>
  </div>
  <script>
    const projects = [
      {{ title: "Interactive Web Platform", cat: "web", desc: "Fast, accessible browser interface." }},
      {{ title: "Design System & Tokens", cat: "design", desc: "Typography, color contrast, and motion." }},
      {{ title: "Realtime Studio App", cat: "web", desc: "Modular state and live preview." }},
    ];
    function render(cat = "all") {{
      const list = cat === "all" ? projects : projects.filter(p => p.cat === cat);
      document.getElementById("workGrid").innerHTML = list.map(p => `<div class="work"><strong>${{p.title}}</strong><p class="sub" style="margin-top:4px">${{p.desc}}</p></div>`).join("");
    }}
    document.querySelectorAll(".fbtn").forEach(b => b.addEventListener("click", () => render(b.dataset.cat)));
    document.getElementById("contactBtn").addEventListener("click", () => alert("Thanks for reaching out!"));
    render();
  </script>
</body>
</html>"""


def _build_converter_html(title: str, cycle: int) -> str:
    return _base_head(
        title,
        """
        .conv-grid { display: grid; grid-template-columns: 1fr auto 1fr; gap: 12px; align-items: center; }
        """,
    ) + f"""
<body>
  <div class="shell" style="max-width:600px">
    <header class="top">
      <div><h1>{_esc(title)}</h1><p class="sub">Instant unit conversion · Cycle {cycle}</p></div>
      <select id="catSel"><option value="len">Length (m ↔ ft)</option><option value="wt">Weight (kg ↔ lb)</option><option value="tmp">Temp (°C ↔ °F)</option></select>
    </header>
    <div class="conv-grid">
      <div><label class="sub" id="l1">Meters</label><input id="v1" type="number" value="1" style="width:100%; margin-top:4px" /></div>
      <strong style="padding-top:18px">⇄</strong>
      <div><label class="sub" id="l2">Feet</label><input id="v2" type="number" value="3.2808" style="width:100%; margin-top:4px" /></div>
    </div>
  </div>
  <script>
    const defs = {{
      len: ["Meters", "Feet", x => x * 3.28084, y => y / 3.28084],
      wt: ["Kilograms", "Pounds", x => x * 2.20462, y => y / 2.20462],
      tmp: ["Celsius (°C)", "Fahrenheit (°F)", c => c * 9/5 + 32, f => (f - 32) * 5/9],
    }};
    const v1 = document.getElementById("v1"), v2 = document.getElementById("v2"), cat = document.getElementById("catSel");
    function syncLabels() {{ const [a, b] = defs[cat.value]; document.getElementById("l1").textContent = a; document.getElementById("l2").textContent = b; v2.value = defs[cat.value][2](Number(v1.value)).toFixed(3); }}
    v1.addEventListener("input", () => {{ v2.value = defs[cat.value][2](Number(v1.value)).toFixed(3); }});
    v2.addEventListener("input", () => {{ v1.value = defs[cat.value][3](Number(v2.value)).toFixed(3); }});
    cat.addEventListener("change", syncLabels);
    syncLabels();
  </script>
</body>
</html>"""


def _build_custom_prompt_app_html(title: str, goal: str, constraints: str, cycle: int) -> str:
    """Build a domain-tailored interactive workspace directly from the user's prompt terms."""
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z0-9_-]{2,}", goal) if w.lower() not in {"build", "create", "make", "with", "that", "this", "from", "app", "application", "please", "want", "need"}]
    entity = words[0].capitalize() if words else "Record"
    secondary = words[1].capitalize() if len(words) > 1 else "Category"
    safe_goal = _esc(goal)
    safe_cons = _esc(constraints or "Standalone interactive browser app")

    return _base_head(
        title,
        """
        .notice { background: #EFF4FF; border: 1px solid #BFC9C4; border-radius: 8px; padding: 10px 12px; font-size: 0.82rem; color: var(--muted); margin-bottom: 14px; }
        .card-item { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 12px; border: 1px solid #DBE5DF; border-radius: 8px; margin-bottom: 8px; }
        """,
    ) + f"""
<body>
  <div class="shell">
    <header class="top">
      <div><h1>{_esc(title)}</h1><p class="sub">{safe_goal} · Cycle {cycle}</p></div>
      <span class="pill" id="countPill">0 { _esc(entity.lower()) }s</span>
    </header>
    <div class="notice">
      <strong>Built for your prompt</strong> ({safe_cons}). For full AI-generated custom code &amp; multi-file architecture, connect Gemini, OpenAI, Claude, or Ollama in <strong>Models</strong>.
    </div>
    <div class="grid-3">
      <div class="kpi"><div class="kpi-label">Total {_esc(entity)}s</div><div class="kpi-val" id="kTotal">0</div></div>
      <div class="kpi"><div class="kpi-label">Active</div><div class="kpi-val" id="kActive">0</div></div>
      <div class="kpi"><div class="kpi-label">Completed</div><div class="kpi-val" id="kDone">0</div></div>
    </div>
    <form id="customForm" class="row" style="margin-bottom:14px">
      <input id="titleIn" type="text" placeholder="Add {_esc(entity.lower())}…" style="flex:2; min-width:180px" required />
      <input id="tagIn" type="text" placeholder="{_esc(secondary)} / detail…" style="flex:1; min-width:140px" />
      <button type="submit">Add {_esc(entity)}</button>
    </form>
    <div class="row" style="margin-bottom:12px">
      <input id="searchIn" type="search" placeholder="Search {_esc(entity.lower())}s…" style="flex:1" />
    </div>
    <div id="list"></div>
  </div>
  <script>
    const storeKey = "agenthq_custom_" + {title!r}.slice(0, 24);
    let entries = JSON.parse(localStorage.getItem(storeKey) || "null") || [
      {{ id: 1, name: "{_esc(entity)} sample #1", tag: "{_esc(secondary)}", done: false }},
      {{ id: 2, name: "{_esc(entity)} sample #2", tag: "Verified", done: true }},
    ];
    function save() {{ localStorage.setItem(storeKey, JSON.stringify(entries)); }}
    function render() {{
      const q = (document.getElementById("searchIn").value || "").toLowerCase();
      const shown = entries.filter(e => e.name.toLowerCase().includes(q) || (e.tag || "").toLowerCase().includes(q));
      const done = entries.filter(e => e.done).length;
      document.getElementById("kTotal").textContent = entries.length;
      document.getElementById("kActive").textContent = entries.length - done;
      document.getElementById("kDone").textContent = done;
      document.getElementById("countPill").textContent = `${{entries.length}} ${_esc(entity.lower())}s`;
      document.getElementById("list").innerHTML = shown.map(e => `
        <div class="card-item">
          <div>
            <strong style="${{e.done ? "text-decoration:line-through;opacity:.65" : ""}}">${{e.name.replace(/</g,"&lt;")}}</strong>
            <div class="sub">${{(e.tag || "{_esc(secondary)}").replace(/</g,"&lt;")}}</div>
          </div>
          <div class="row">
            <button type="button" class="ghost" onclick="tog(${{e.id}})">${{e.done ? "Reopen" : "Complete"}}</button>
            <button type="button" class="danger" onclick="rem(${{e.id}})">✕</button>
          </div>
        </div>`).join("") || '<p class="sub" style="text-align:center;padding:18px">No matching entries.</p>';
    }}
    window.tog = id => {{ const e = entries.find(x => x.id === id); if (e) e.done = !e.done; save(); render(); }};
    window.rem = id => {{ entries = entries.filter(x => x.id !== id); save(); render(); }};
    document.getElementById("customForm").addEventListener("submit", e => {{
      e.preventDefault();
      const name = document.getElementById("titleIn").value.trim(), tag = document.getElementById("tagIn").value.trim();
      if (!name) return;
      entries.unshift({{ id: Date.now(), name, tag: tag || "{_esc(secondary)}", done: false }});
      e.target.reset(); save(); render();
    }});
    document.getElementById("searchIn").addEventListener("input", render);
    render();
  </script>
</body>
</html>"""


def build_prompt_driven_simulation(
    role: str,
    goal: str,
    constraints: str,
    cycle: int,
    auto_fix: bool,
    builders: dict[str, Any],
) -> str:
    """Produce Researcher, Coder, QA, and Reviewer responses tailored directly to `goal`."""
    kind = _detect_app_kind(goal)
    title = _extract_title(goal)

    if role == "researcher":
        return (
            f"# Research Brief: {title}\n\n"
            f"## 1. Problem Framing & Architecture\n"
            f"- **Requested Application:** {goal}\n"
            f"- **Detected Domain:** `{kind}`\n"
            f"- **Constraints:** {constraints or 'Standalone interactive HTML5/CSS/JS + Python validation engine'}\n\n"
            f"## 2. Functional Requirements\n"
            f"1. **Dedicated Interactive UI:** Deliver `{title}` directly in `index.html` with live client-side state and interactive controls.\n"
            f"2. **Core Python Module:** Provide modular validation & domain logic in `src/core.py`.\n"
            f"3. **Automated Tests:** Verify core behavior in `tests/test_core.py`.\n\n"
            f"## 3. Acceptance Criteria\n"
            f"- Application in `index.html` must specifically implement `{title}` (no unrelated template).\n"
            f"- All Python modules must pass AST syntax and boundary validation.\n"
        )

    if role == "coder":
        if kind == "notepad":
            html_code = builders["notepad"](cycle, auto_fix)
        elif kind == "ecommerce":
            html_code = builders["ecommerce"](cycle, auto_fix)
        elif kind == "todo":
            html_code = builders["todo"](cycle)
        elif kind == "calculator":
            html_code = builders["calculator"](cycle)
        elif kind == "pomodoro":
            html_code = _build_pomodoro_html(title, cycle)
        elif kind == "snake":
            html_code = _build_snake_html(title, cycle)
        elif kind == "tictactoe":
            html_code = _build_tictactoe_html(title, cycle)
        elif kind == "expense":
            html_code = _build_expense_html(title, cycle)
        elif kind == "weather":
            html_code = _build_weather_html(title, cycle)
        elif kind == "url_shortener":
            html_code = _build_url_shortener_html(title, cycle)
        elif kind == "quiz":
            html_code = _build_quiz_html(title, cycle)
        elif kind == "password":
            html_code = _build_password_html(title, cycle)
        elif kind == "habit":
            html_code = _build_habit_html(title, cycle)
        elif kind == "kanban":
            html_code = _build_kanban_html(title, cycle)
        elif kind == "chat":
            html_code = _build_chat_html(title, cycle)
        elif kind == "portfolio":
            html_code = _build_portfolio_html(title, goal, cycle)
        elif kind == "converter":
            html_code = _build_converter_html(title, cycle)
        else:
            html_code = _build_custom_prompt_app_html(title, goal, constraints, cycle)

        buggy_guard = (
            "    # Draft omits empty-input guard in Cycle 1 (QA will flag)\n"
            if auto_fix and cycle == 1
            else "    if not value.strip():\n        raise ValueError('input cannot be empty')\n"
        )
        return (
            f"# Implementation Package (Cycle {cycle} — {title})\n\n"
            f"Built `{title}` directly from the Research Brief.\n\n"
            f"### File: `index.html`\n"
            f"```html\n{html_code}\n```\n\n"
            f"### File: `src/core.py`\n"
            f"```python\n"
            f"\"\"\"Core domain validation and state helper for {title}.\"\"\"\n\n"
            f"APP_KIND = {kind!r}\n\n\n"
            f"def process_entry(value: str) -> str:\n"
            f"{buggy_guard}"
            f"    return value.strip()\n"
            f"```\n\n"
            f"### File: `tests/test_core.py`\n"
            f"```python\n"
            f"import unittest\n"
            f"from src.core import APP_KIND, process_entry\n\n\n"
            f"class TestApplicationCore(unittest.TestCase):\n"
            f"    def test_app_kind_matches_prompt(self) -> None:\n"
            f"        self.assertEqual(APP_KIND, {kind!r})\n\n"
            f"    def test_process_entry_trims_valid_input(self) -> None:\n"
            f"        self.assertEqual(process_entry('  ready  '), 'ready')\n\n"
            f"    def test_process_entry_rejects_blank(self) -> None:\n"
            f"        with self.assertRaises(ValueError):\n"
            f"            process_entry('   ')\n"
            f"```\n"
        )

    if role == "qa":
        if cycle == 1 and auto_fix:
            return (
                f"# QA Verification Report (Cycle {cycle})\n\n"
                f"**Verdict:** NEEDS_FIX\n"
                f"**Coverage Estimate:** 80%\n\n"
                f"## Test Matrix\n"
                f"| ID | Category | Assertion | Status |\n"
                f"| --- | --- | --- | --- |\n"
                f"| QA-01 | Prompt Alignment | `index.html` implements {title} ({kind}) | PASS |\n"
                f"| QA-02 | Backend AST | Python modules parse with 0 syntax errors | PASS |\n"
                f"| QA-03 | Input Validation | `process_entry` rejects blank whitespace inputs | FAIL |\n\n"
                f"## Defects Found\n"
                f"1. **[HIGH] Missing blank-input guard (`QA-03`)**: `process_entry` in `src/core.py` accepts whitespace-only values.\n"
            )
        return (
            f"# QA Verification Report (Cycle {cycle})\n\n"
            f"**Verdict:** PASS\n"
            f"**Coverage Estimate:** 96%\n\n"
            f"## Test Matrix\n"
            f"| ID | Category | Assertion | Status |\n"
            f"| --- | --- | --- | --- |\n"
            f"| QA-01 | Prompt Alignment | `index.html` implements {title} ({kind}) | PASS |\n"
            f"| QA-02 | Backend AST | Python modules parse with 0 syntax errors | PASS |\n"
            f"| QA-03 | Input Validation | `process_entry` rejects blank whitespace inputs | PASS |\n\n"
            f"## Defects Found\n"
            f"None — all checks passed.\n"
        )

    return (
        f"# Whole-Project Executive Review: {title}\n\n"
        f"**Overall Score:** 95/100\n"
        f"**Release Verdict:** APPROVED FOR RELEASE\n\n"
        f"## Scorecard Breakdown\n"
        f"- **Architecture & Modularity:** 96/100 — Standalone `{kind}` implementation tailored to user prompt.\n"
        f"- **Code Quality & Maintainability:** 95/100 — Clean separation between browser UI and Python core.\n"
        f"- **QA Coverage & Verification:** 95/100 — Verified prompt alignment, AST syntax, and validation boundaries.\n"
        f"- **Security & Robustness:** 94/100 — Safe DOM escaping and zero external runtime dependencies.\n\n"
        f"## Cross-Agent Synthesis\n"
        f"- **Researcher** scoped `{title}` directly from the user's requirements.\n"
        f"- **Coder** built a working interactive application matching the prompt.\n"
        f"- **QA Engineer** verified AST checks and boundary handling across cycles.\n"
    )
