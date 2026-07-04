# Project 02 — AI Agent Platform ⭐⭐⭐⭐⭐

> **Role Target:** AI Engineer · Agentic AI Engineer · LLM Engineer  
> **Difficulty:** Advanced  
> **Estimated Build Time:** 8–10 weeks (MVP in 3 weeks)

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [System Architecture](#2-system-architecture)
3. [Agent Catalog](#3-agent-catalog)
4. [Technology Stack](#4-technology-stack)
5. [Database Schema](#5-database-schema)
6. [API Design](#6-api-design)
7. [AI/ML Components](#7-aiml-components)
8. [Project Structure](#8-project-structure)
9. [MCP Support](#9-mcp-support)
10. [Security Design](#10-security-design)
11. [Deployment & DevOps](#11-deployment--devops)
12. [Interview Preparation](#12-interview-preparation)

---

## 1. Project Overview

A **lightweight platform for creating, running, and orchestrating AI agents** — each agent specializes in a domain (research, coding, email, data analysis) and can collaborate on complex multi-step tasks. Think of it as your own internal team of AI specialists.

### Problem Statement

Single LLM calls fail on complex tasks requiring multiple tools, memory, and decision-making. This platform wraps specialized agents with tools, memory, and orchestration so complex tasks get broken down, delegated, and completed automatically.

### Core Value Proposition

```
User: "Research the top 5 AI startups in 2025, analyze their funding data, and draft an investor email"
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
│  Calculator │ Wikipedia │ Weather │ Slack │ PDF Reader        │
└──────────────────────────────────────────────────────────────┘
       │
┌──────▼──────────────────────────────────────────────────────┐
│                 MEMORY & STATE LAYER                         │
│   Short-term (Redis) │ Long-term (PostgreSQL) │ Episodic     │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. Agent Catalog

### Research Agent
- **Tools:** Web search, Wikipedia, ArXiv, news APIs, URL scraper
- **Use case:** Market research, literature review, competitor analysis
- **Memory:** Saves research summaries for reuse

### Coding Agent
- **Tools:** Python REPL, code linter, GitHub API, documentation search
- **Use case:** Code generation, bug fixing, code review, unit test writing
- **Safety:** Sandboxed execution (Docker container per run)

### Email Agent
- **Tools:** Gmail read/write, calendar, contact lookup
- **Use case:** Email drafting, inbox summarization, meeting scheduling
- **Safety:** Requires explicit user confirmation before sending

### Data Analysis Agent
- **Tools:** Pandas executor, Matplotlib, SQL executor, CSV reader
- **Use case:** Dataset analysis, chart generation, statistical summaries
- **Output:** Charts + written insights

### Resume Agent
- **Tools:** PDF reader, job description parser, scoring rubric
- **Use case:** ATS scoring, resume gap analysis, tailored resume rewriting

### Medical Agent
- **Tools:** PubMed API, drug interaction DB, symptom checker
- **Use case:** Medical research, literature search
- **Disclaimer:** Always shows "consult a doctor" disclaimer

### SQL Agent
- **Tools:** DB schema reader, SQL executor, query optimizer
- **Use case:** Natural language to SQL, query explanation, optimization

---

## 4. Technology Stack

| Layer | Technology | Why |
|---|---|---|
| API | FastAPI | Async, WebSocket support |
| Agent Framework | LangChain Agents | Tool calling, ReAct loop |
| Multi-Agent | LangGraph | Stateful agent workflows |
| LLM | GPT-4o / Claude 3.5 | Best tool calling accuracy |
| Memory (short-term) | Redis | Fast in-memory state |
| Memory (long-term) | PostgreSQL + pgvector | Semantic memory search |
| Code Execution | Docker sandbox | Safe Python execution |
| Task Queue | Celery | Background agent runs |
| Message Broker | Redis / Kafka | Agent event streaming |
| Real-time Updates | WebSocket | Live task progress |
| Database | PostgreSQL | Users, tasks, history |
| Deployment | Docker + Kubernetes | Production |

---

## 5. Database Schema

```sql
CREATE TABLE agents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,            -- research, coding, email...
    description TEXT,
    system_prompt TEXT NOT NULL,
    tools JSONB NOT NULL,                  -- list of tool names
    max_iterations INT DEFAULT 10,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    title VARCHAR(500) NOT NULL,
    description TEXT,
    assigned_agents JSONB,                 -- list of agent IDs
    status VARCHAR(50) DEFAULT 'pending',  -- pending, running, completed, failed
    result JSONB,
    error_message TEXT,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE agent_steps (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id UUID REFERENCES tasks(id),
    agent_id UUID REFERENCES agents(id),
    step_number INT NOT NULL,
    thought TEXT,                          -- agent's reasoning
    action VARCHAR(255),                   -- tool called
    action_input JSONB,                    -- tool arguments
    observation TEXT,                      -- tool result
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE agent_memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    agent_id UUID REFERENCES agents(id),
    memory_type VARCHAR(50),               -- episodic, semantic, procedural
    content TEXT NOT NULL,
    embedding VECTOR(1536),
    importance_score FLOAT DEFAULT 0.5,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

---

## 6. API Design

```
POST   /api/v1/tasks                      # Create new task
GET    /api/v1/tasks                      # List user tasks
GET    /api/v1/tasks/{id}                 # Task status + steps
DELETE /api/v1/tasks/{id}/cancel          # Cancel running task

GET    /api/v1/agents                     # List available agents
POST   /api/v1/agents                     # Create custom agent
PUT    /api/v1/agents/{id}                # Update agent config

GET    /api/v1/memory/{agent_id}          # Get agent memories
DELETE /api/v1/memory/{memory_id}         # Delete memory

WS     /ws/tasks/{id}                     # Real-time task progress
```

---

## 7. AI/ML Components

### ReAct Agent Loop

```python
from langchain.agents import AgentExecutor, create_react_agent
from langchain import hub

class ResearchAgent:
    """
    ReAct pattern: Reason → Act → Observe → Repeat
    """

    def __init__(self, llm, tools):
        prompt = hub.pull("hwchase17/react")
        agent = create_react_agent(llm, tools, prompt)
        self.executor = AgentExecutor(
            agent=agent,
            tools=tools,
            verbose=True,
            max_iterations=10,
            handle_parsing_errors=True,
            early_stopping_method="generate"
        )

    async def run(self, task: str, context: dict = {}) -> dict:
        result = await self.executor.ainvoke({
            "input": task,
            "context": str(context)
        })
        return {
            "output": result["output"],
            "steps": result.get("intermediate_steps", [])
        }
```

### Multi-Agent Workflow with LangGraph

```python
from langgraph.graph import StateGraph, END
from typing import TypedDict

class WorkflowState(TypedDict):
    task: str
    research_result: str
    analysis_result: str
    final_report: str

def build_research_analysis_workflow(research_agent, data_agent):
    workflow = StateGraph(WorkflowState)

    workflow.add_node("research", lambda s: {
        "research_result": research_agent.run(s["task"])
    })
    workflow.add_node("analyze", lambda s: {
        "analysis_result": data_agent.run(s["research_result"])
    })
    workflow.add_node("report", lambda s: {
        "final_report": format_report(s)
    })

    workflow.set_entry_point("research")
    workflow.add_edge("research", "analyze")
    workflow.add_edge("analyze", "report")
    workflow.add_edge("report", END)

    return workflow.compile()
```

### Agent Memory System

```python
class AgentMemory:
    """
    Short-term: Redis (current session context)
    Long-term:  PostgreSQL + pgvector (cross-session facts)
    Episodic:   Task history for learning patterns
    """

    async def remember(self, agent_id: str, content: str,
                       memory_type: str = "episodic"):
        embedding = await self.embedder.embed(content)
        await self.db.execute("""
            INSERT INTO agent_memories
            (agent_id, content, embedding, memory_type)
            VALUES ($1, $2, $3, $4)
        """, agent_id, content, embedding, memory_type)

    async def recall(self, agent_id: str, query: str,
                     top_k: int = 5) -> list[str]:
        query_embedding = await self.embedder.embed(query)
        results = await self.db.fetch("""
            SELECT content FROM agent_memories
            WHERE agent_id = $1
            ORDER BY embedding <=> $2
            LIMIT $3
        """, agent_id, query_embedding, top_k)
        return [r["content"] for r in results]
```

---

## 8. Project Structure

```
ai-agent-platform/
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   │   ├── base_agent.py
│   │   │   ├── research_agent.py
│   │   │   ├── coding_agent.py
│   │   │   ├── email_agent.py
│   │   │   ├── data_agent.py
│   │   │   ├── resume_agent.py
│   │   │   ├── medical_agent.py
│   │   │   └── sql_agent.py
│   │   ├── tools/
│   │   │   ├── web_search.py
│   │   │   ├── code_executor.py
│   │   │   ├── gmail.py
│   │   │   ├── calculator.py
│   │   │   └── file_reader.py
│   │   ├── workflows/
│   │   │   ├── orchestrator.py
│   │   │   └── langgraph_flows.py
│   │   ├── memory/
│   │   │   └── agent_memory.py
│   │   ├── api/
│   │   │   ├── tasks.py
│   │   │   ├── agents.py
│   │   │   └── websocket.py
│   │   └── tasks/
│   │       └── run_agent.py
├── docker-compose.yml
└── kubernetes/
```

---

## 9. MCP Support

The platform supports **Model Context Protocol (MCP)** — agents can expose tools as MCP servers, enabling integration with Claude Desktop, Cursor, and other MCP clients.

```python
# Example: Research Agent as MCP Server
from mcp.server import Server
from mcp.types import Tool

mcp_server = Server("research-agent")

@mcp_server.list_tools()
async def list_tools():
    return [
        Tool(name="web_search", description="Search the web for information"),
        Tool(name="summarize_url", description="Summarize content from a URL"),
    ]

@mcp_server.call_tool()
async def call_tool(name: str, arguments: dict):
    if name == "web_search":
        return await research_agent.web_search(arguments["query"])
```

---

## 10. Security Design

- Code execution runs in isolated Docker containers (no network access, limited CPU/memory)
- Each container destroyed after execution
- Email agent requires human-in-the-loop confirmation before sending
- Tool allowlist per agent (agents can't use tools outside their scope)
- Rate limiting: max 10 concurrent agent runs per user
- Audit log: every tool call logged with inputs/outputs

---

## 11. Deployment & DevOps

```yaml
services:
  api:
    build: ./backend
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
  celery_worker:
    command: celery -A app.tasks worker --concurrency=4
  code_sandbox:
    image: python:3.11-slim
    security_opt:
      - no-new-privileges:true
    read_only: true
    tmpfs:
      - /tmp
```

---

## 12. Interview Preparation

**How to explain it:**
> "I built a multi-agent platform using LangChain and LangGraph where specialized agents — research, coding, email, data analysis — collaborate on complex tasks. The key design decision was using LangGraph for stateful workflows instead of simple chains, because it handles branching logic, error recovery, and agent-to-agent communication. I also built a two-tier memory system: Redis for short-term session state and PostgreSQL with pgvector for long-term semantic memory retrieval."

**Key interview questions:**
- What is the ReAct pattern? Why does it work better than simple prompting?
- When should you use multiple agents vs. a single agent with many tools?
- How do you handle an agent that gets stuck in an infinite loop?
- What are the risks of giving agents tool access? How do you mitigate them?
- How does LangGraph differ from LangChain LCEL?
- How would you evaluate agent quality at scale?

---

*Built by Mohammad Asif | AI Engineer Portfolio*  
*Stack: FastAPI · LangChain · LangGraph · PostgreSQL · Redis · Docker · Kubernetes*

---

## 13. Build Log & Getting Started

### Stage 1 — Foundation (completed)

FastAPI app factory · typed settings (pydantic-settings) · structlog JSON logging with request-ID middleware · async SQLAlchemy 2 + Alembic · Redis client lifecycle · K8s-style liveness/readiness probes · multi-stage Dockerfile (non-root) · Docker Compose (API + pgvector Postgres + Redis) · GitHub Actions CI · 9 passing unit tests.

### Run locally

```bash
cp backend/.env.example backend/.env   # add your GROQ_API_KEY
make up                                # full stack via Docker Compose
# or: make install && make dev         # API only, needs local PG/Redis
make test
```

Health checks: `GET /api/v1/health/live` · `GET /api/v1/health/ready`
