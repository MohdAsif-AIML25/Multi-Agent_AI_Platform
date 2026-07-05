# Multi-Agent AI Platform ⭐⭐⭐⭐⭐

> **Production-ready multi-agent AI platform** — specialized AI agents (research, coding, email, data analysis) that collaborate on complex multi-step tasks.
>
> **Role Target:** AI Engineer · Agentic AI Engineer · LLM Engineer
> **Stack:** FastAPI · LangChain · LangGraph · PostgreSQL + pgvector · Redis · Celery · Docker · Kubernetes · AWS

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [System Architecture](#2-system-architecture)
3. [Agent Catalog](#3-agent-catalog)
4. [Technology Stack](#4-technology-stack)
5. [Database Schema](#5-database-schema)
6. [API Design](#6-api-design)
7. [Project Structure](#7-project-structure)
8. [Security Design](#8-security-design)
9. [Getting Started](#9-getting-started)
10. [Build Log](#10-build-log)
11. [Interview Preparation](#11-interview-preparation)

---

## 1. Project Overview

A platform for creating, running, and orchestrating AI agents. Each agent specializes in a domain and can collaborate on complex multi-step tasks — your own internal team of AI specialists.

**Problem:** single LLM calls fail on complex tasks that require multiple tools, memory, and decision-making. This platform wraps specialized agents with tools, memory, and orchestration so complex tasks get broken down, delegated, and completed automatically.

```
User: "Research the top 5 AI startups in 2025, analyze their funding data,
       and draft an investor email"

Platform:
  → Research Agent   searches the web, collects data
  → Data Agent       analyzes funding trends, generates charts
  → Email Agent      drafts professional investor email
  → Result           delivered as formatted report + email draft
```

---

## 2. System Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                      CLIENT LAYER                            │
│            React UI │ REST API │ WebSocket (live updates)    │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────┐
│                   ORCHESTRATION LAYER                         │
│          Task Planner │ Agent Router │ Workflow Engine        │
└──────┬──────────┬──────────┬──────────┬──────────┬───────────┘
       │          │          │          │          │
  ┌────▼──┐  ┌───▼───┐  ┌───▼───┐  ┌───▼───┐  ┌──▼──────┐
  │Research│ │Coding │  │Email  │  │Data   │  │Medical  │
  │Agent  │  │Agent  │  │Agent  │  │Agent  │  │Agent    │
  └────┬──┘  └───┬───┘  └───┬───┘  └───┬───┘  └──┬──────┘
       │          │          │          │          │
┌──────▼──────────▼──────────▼──────────▼──────────▼──────────┐
│                    TOOL REGISTRY                              │
│  Web Search │ Code Executor │ Gmail │ PostgreSQL │ File I/O   │
└──────────────────────────────────────────────────────────────┘
       │
┌──────▼──────────────────────────────────────────────────────┐
│                 MEMORY & STATE LAYER                         │
│   Short-term (Redis) │ Long-term (PostgreSQL + pgvector)     │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. Agent Catalog

| Agent | Tools | Use Case |
|---|---|---|
| **Research** | Web search, Wikipedia, ArXiv, URL scraper | Market research, literature review |
| **Coding** | Python REPL (Docker sandbox), linter, GitHub API | Code generation, review, tests |
| **Email** | Gmail read/write, calendar | Drafting, summarization (human-in-the-loop before send) |
| **Data Analysis** | Pandas, Matplotlib, SQL executor | Dataset analysis, charts, insights |
| **Resume** | PDF reader, JD parser, scoring rubric | ATS scoring, gap analysis |
| **Medical** | PubMed API, drug interaction DB | Medical literature search (with disclaimer) |
| **SQL** | Schema reader, SQL executor, optimizer | NL→SQL, query explanation |
| **Supervisor / Planner** | — | Task decomposition, agent routing (LangGraph) |

---

## 4. Technology Stack

| Layer | Technology | Why |
|---|---|---|
| API | FastAPI | Async-first, WebSockets, OpenAPI out of the box |
| Agent Framework | LangChain + LangGraph | Tool calling + stateful multi-agent workflows |
| LLM | Groq (Llama 3.3 70B) primary, provider factory for OpenAI/Anthropic | Free tier, fast inference; swap providers without code changes |
| Memory (short-term) | Redis | Sub-ms session state |
| Memory (long-term) | PostgreSQL + pgvector | Semantic memory search, one DB to operate |
| Task Queue | Celery | Background agent runs with retries |
| Real-time | WebSocket | Live task progress streaming |
| Migrations | Alembic (async) | Schema versioning |
| Deployment | Docker → Kubernetes → AWS | Production path |
| CI/CD | GitHub Actions | Lint (ruff) + tests + image build on every push |

---

## 5. Database Schema

Core tables (introduced stage by stage): `users`, `tasks`, `agents`, `workflows`, `messages`, `agent_steps`, `agent_memories` (pgvector embeddings), `prompt_templates`, `audit_logs`, `tool_logs`.

All tables share `UUIDMixin` (server-generated UUID PK) and `TimestampMixin` (DB-maintained `created_at`/`updated_at`).

---

## 6. API Design

```
POST   /api/v1/tasks                # Create task           (Stage 4+)
GET    /api/v1/tasks/{id}           # Task status + steps
GET    /api/v1/agents               # List agents
WS     /ws/tasks/{id}               # Real-time progress

GET    /api/v1/health/live          # Liveness probe        (Stage 1 ✅)
GET    /api/v1/health/ready         # Readiness probe       (Stage 1 ✅)
```

---

## 7. Project Structure

```
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app factory + lifespan
│   │   ├── middleware.py        # Request-ID + access logging
│   │   ├── core/                # config (pydantic-settings), structlog setup
│   │   ├── db/                  # async engine, session DI, Base + mixins
│   │   ├── cache/               # Redis client lifecycle
│   │   └── api/v1/              # versioned routers (health, ...)
│   ├── alembic/                 # async migration environment
│   ├── tests/                   # pytest (dependency-override fakes)
│   ├── Dockerfile               # multi-stage, non-root
│   └── pyproject.toml           # ruff, mypy strict, pytest config
├── docker-compose.yml           # api + pgvector Postgres 16 + Redis 7
├── .github/workflows/ci.yml     # lint → test → docker build
└── Makefile
```

---

## 8. Security Design

- JWT access + refresh tokens, bcrypt hashing, RBAC (Stage 2)
- Code execution in isolated Docker containers — no network, CPU/memory limits
- Human-in-the-loop confirmation before email sends
- Tool allowlist per agent; audit log for every tool call
- Rate limiting per user; secrets only via environment variables
- API docs disabled in production

---

## 9. Getting Started

```bash
# 1. Configure environment
cp backend/.env.example backend/.env    # add your GROQ_API_KEY (free: console.groq.com)

# 2. Run the full stack
make up                                  # docker compose: API + Postgres + Redis

# 3. Verify
curl http://localhost:8000/api/v1/health/ready

# Development
make install && make dev                 # hot-reload API (needs local PG/Redis)
make test                                # run test suite
make lint                                # ruff check + format check
```

---

## 10. Build Log

### ✅ Stage 1 — Foundation
FastAPI app factory · typed settings (pydantic-settings) · structlog JSON logging with request-ID middleware · async SQLAlchemy 2 + Alembic · Redis client lifecycle · K8s liveness/readiness probes · multi-stage non-root Dockerfile · Docker Compose (pgvector PG16 + Redis 7) · GitHub Actions CI · 9 passing unit tests.

### ✅ Stage 2 — Users, Auth & RBAC
User model + first Alembic migration (native PG enum roles) · bcrypt password hashing · JWT access (15 min, stateless) + refresh (7 d, Redis-backed jti, single-use rotation) · logout revocation · RBAC via `require_roles` dependency · repository + service layers · 22 new tests (31 total).

### Planned
Stage 3: LLM provider factory + first ReAct agent → Stage 4: Tasks API + Celery → Stage 5: LangGraph supervisor workflow → Stage 6: Memory (Redis + pgvector) → Stage 7: WebSocket streaming → Stage 8: Observability → Stage 9: K8s + AWS deployment.

---

## 11. Interview Preparation

**Elevator pitch:**
> "I built a multi-agent platform using LangChain and LangGraph where specialized agents — research, coding, email, data analysis — collaborate on complex tasks. The key design decision was LangGraph for stateful workflows instead of simple chains, because it handles branching, error recovery, and agent-to-agent communication. I also built a two-tier memory system: Redis for short-term session state and PostgreSQL with pgvector for long-term semantic memory."

**Key questions to be ready for:**
- What is the ReAct pattern? Why does it beat plain prompting?
- Multiple agents vs. a single agent with many tools — when and why?
- How do you stop an agent stuck in an infinite loop?
- Risks of giving agents tool access, and mitigations?
- Why liveness and readiness probes must be different?
- Why an app factory + dependency injection instead of module-level globals?

---

*Built by Mohammad Asif · mohdasif.m1996@gmail.com*
