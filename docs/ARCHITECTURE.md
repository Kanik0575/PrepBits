# PrepBits Architecture

PrepBits is a local-first AI DSA mentor designed to be credible on a resume while still being usable every day.

## Components

| Layer | Current implementation | Upgrade path |
| --- | --- | --- |
| Desktop | `desktop.py` launches a local window via pywebview, with browser fallback | Package with PyInstaller |
| Backend | FastAPI app in `prepbits/app.py` | Add auth and hosted deployment |
| Database | SQLite in `prepbits.db` | Supabase Postgres adapter |
| Memory | SM-2 spaced repetition in `prepbits/services/sm2.py` | Topic embeddings and forgetting curves |
| Agents | Planner, Tutor, Reviewer, Quizzer, Memory in `prepbits/agents.py` | Add deeper tool-routing and eval loops |
| LangGraph | Planner graph in `prepbits/graph.py` loads memory and ranks the review queue | Multi-agent graph with evaluator nodes |
| LLM | Mock, Ollama, Gemini API, Anthropic API | Add streaming and evals |
| MCP | `prepbits/mcp_server.py` exposes tools to Claude Desktop | Add resources and prompt templates |
| Integrations | Telegram script and LeetCode extension prototype | Discord, VS Code, calendar |

## Agent Loop

1. Pull progress, due reviews, weak topics, and recent sessions.
2. Run LangGraph planner state through memory loading and review-queue ranking.
3. Generate a study plan or interview drill.
4. Save tutor/reviewer/quiz sessions.
5. Save attempt quality and update SM-2 schedule.

## Why It Is Resume-Worthy

- Real backend with FastAPI and typed APIs.
- Persistent learning memory, not a chat wrapper.
- Actual CS scheduling algorithm: SM-2.
- Local-first provider strategy: no paid API required.
- MCP integration for Claude Desktop.
- Clear upgrade path to Supabase, Qdrant/Chroma, and LangGraph orchestration.
