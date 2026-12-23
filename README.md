# Repo Onboarding Agent

Joining a new codebase is awkward. You open the folder, see dozens of files, and have no idea where to start. Usually you find a senior engineer and ask, "Can you walk me through this?"

This project tries to be that engineer. Point it at a GitHub repository, ask a question, and it explores the code to answer it.

> **The goal is understanding code, not writing it.** It is not a code generator like Copilot or Cursor.

## What you can ask

- "How is this project structured?"
- "Where does a request enter the app, and where does it go next?"
- "Which files should I read first?"
- "How do these two modules depend on each other?"

## Why an agent, and not just RAG?

A basic RAG system embeds the code, searches once, and answers from whatever came back. That works for "find me the function that does X". It struggles when the answer is spread across several files, because one search can't know what it will need next.

A developer doesn't read code that way. You open one file, notice an import, follow it, and keep going until it makes sense. This agent is built around the same loop:

```mermaid
flowchart LR
    Q[Your question] --> P[Planner]
    P --> E[Explorer]
    E --> C{Confident enough?}
    C -- No --> P
    C -- Yes --> S[Synthesizer]
    S --> A[Answer]
```

1. **Planner** decides what to look at next, based on what has been found so far.
2. **Explorer** goes and looks.
3. **Confidence check** asks whether there is enough to answer.
4. **Synthesizer** writes the explanation.

Vector search is still used, but as one tool for the agent rather than the whole system.

## How a repository gets prepared

When you submit a repo, a background task takes it through these stages:

`cloning → parsing → indexing → ready`

1. **Cloning:** a shallow clone into `workspace/{repo_id}/`.
2. **Parsing:** source files are collected (ignored folders are skipped) and turned into code chunks.
3. **Indexing:** each chunk is embedded locally and stored in Qdrant.
4. **Ready:** you can start asking questions.

## Tech stack

| Part | Choice | Why |
|---|---|---|
| API | FastAPI | Thin async layer with streaming support |
| Agent | LangGraph | Explicit control over each step and loop |
| LLM | Gemini (`gemini-3.5-flash-lite`) | Called with the OpenAI SDK through Gemini's compatible endpoint |
| Embeddings | `all-MiniLM-L6-v2` | Free, runs locally, 384 dimensions |
| Vector store | Qdrant | Runs locally with Docker Compose |
| Cloning | GitPython | Simple shallow clones from Python |
| Config | pydantic-settings | Typed settings from the environment |

The LLM sits behind `app/llm/client.py`, so changing provider doesn't mean rewriting the agent.

## Getting started

You need Python, Docker, Git and a Gemini API key.

```bash
git clone <your-repo-url>
cd <repo-folder>

# Start Qdrant
docker compose up -d

# Set up the backend (the venv lives inside backend/)
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux
pip install -e .
```

Add your Gemini API key to a `.env` file (see `app/config.py` for the variable names), then run this from `backend/`:

```bash
uvicorn app.main:app --reload --reload-dir app
```

The interactive API docs are at `http://localhost:8000/docs`.

## API

| Method | Endpoint | What it does |
|---|---|---|
| `GET` | `/health` | Checks that the server is up |
| `POST` | `/repos` | Submits a repository for processing |
| `GET` | `/repos/{id}/status` | Shows which stage it has reached |
| `POST` | `/ask` | Asks a question about a ready repository |
| `GET` | `/ask/{session_id}` | Fetches a question session |

Typical flow: submit a repo, wait for `ready`, then ask. Request and response shapes are listed at `/docs`.

## Current status

**Working:** the backend runs end to end, from cloning through to the agent's answer.

**In progress:** a dark, chat-style frontend with a repository tree map, on the `feature/frontend` branch.

**Known limitations**

- Repository and session records are kept in memory, so restarting the server clears them.
- Files are currently chunked whole. Syntax-aware chunking with tree-sitter is part of the design.

## Roadmap

- **Git history awareness**, so the agent can explain why code changed, not only what it does. This is the top priority.
- **Agent vs. RAG benchmark** to measure whether the agent approach actually answers better.
- **Live exploration graph** to watch the agent's path through the code.
- **MCP tool server** to expose the tools to other clients.
- **LangSmith** tracing and evaluation.
