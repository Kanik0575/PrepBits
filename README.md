# PrepBits

**PrepBits is a local-first AI DSA mentor built as a resume-grade full-stack/agent project.**

It plans your daily Striver-style DSA practice, remembers weak topics, schedules spaced repetition with SM-2, explains concepts, reviews code, and runs mock interview drills.

> Built to be useful first, impressive second: real backend, persistent memory, local model support, MCP integration, and polished desktop UX.

![PrepBits dashboard](docs/prepbits-dashboard.png)

## What It Does

- **Planner agent:** Generates today's DSA plan from progress, due reviews, weak topics, and available time.
- **Tutor agent:** Explains concepts using local notes and problem context.
- **Reviewer agent:** Reviews pasted code for correctness, complexity, edge cases, and interview follow-ups.
- **Quizzer agent:** Runs mock interview drills by topic and difficulty.
- **Memory agent:** Tracks attempts, quality, solved state, weak notes, and next due review.
- **SM-2 scheduler:** Uses the spaced-repetition algorithm behind serious flashcard systems.
- **MCP server:** Plugs PrepBits tools into Claude Desktop.
- **Telegram reminder:** Sends a daily plan to mobile when configured.
- **LeetCode extension prototype:** Local extension hook for future auto-logging.

## Stack

- Python
- FastAPI
- SQLite by default
- LangGraph planner state graph
- Optional Ollama, Gemini API, or Anthropic API provider
- MCP Python SDK
- pywebview desktop launcher
- Vanilla HTML/CSS/JS UI for zero npm dependency

I originally planned a Next.js frontend, but this machine currently has Node without npm/pnpm/bun available. This implementation prioritizes a working, polished, free local app. The backend is already ready for a future Next.js frontend.

## Quick Start

```bash
cd PrepBits
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python run.py
```

Open:

```text
http://127.0.0.1:8765
```

Desktop mode:

```bash
python desktop.py
```

## Free AI Setup

Default mode uses a deterministic mock mentor so the app works immediately.

For a free local model:

```bash
ollama pull llama3.1:8b
```

Then edit `.env`:

```text
PREPBITS_PROVIDER=ollama
OLLAMA_MODEL=llama3.1:8b
```

For Gemini or Claude API, add keys to `.env`. Claude Pro subscription is not the same as Claude API access, so this app does not assume paid API credentials.

## Claude Desktop MCP

After installing requirements, add a server entry to Claude Desktop config:

```json
{
  "mcpServers": {
    "prepbits": {
      "command": "python",
      "args": [
        "/absolute/path/to/PrepBits/prepbits/mcp_server.py"
      ]
    }
  }
}
```

Tools exposed:

- `prepbits_daily_plan`
- `prepbits_memory_report`
- `prepbits_problem_list`
- `prepbits_mark_attempt`

## Telegram Reminder

Add to `.env`:

```text
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHAT_ID=...
```

Then run:

```bash
python scripts/send_telegram_plan.py
```

## Import Your Own Sheet

Prepare a CSV with columns like `title,topic,difficulty,url,pattern,hint`, then:

```bash
python scripts/import_striver_csv.py striver.csv
```

## Project Structure

```text
prepbits/
  app.py              FastAPI routes
  agents.py           planner/tutor/reviewer/quizzer/memory logic
  graph.py            LangGraph planner state graph
  db.py               SQLite schema and queries
  llm.py              mock/Ollama/Gemini/Anthropic providers
  mcp_server.py       Claude Desktop MCP tools
  services/sm2.py     spaced repetition algorithm
  static/             local UI
scripts/
  send_telegram_plan.py
  import_striver_csv.py
extensions/
  leetcode-autologger/
docs/
  ARCHITECTURE.md
```

## Roadmap

- Package as a signed desktop app.
- Add Supabase adapter.
- Add Chroma/Qdrant vector memory.
- Replace agent functions with a full LangGraph state graph.
- Add VS Code extension.
- Add voice mock interviews with Whisper + local TTS.
- Add evals for review quality.
