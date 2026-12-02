# J.A.R.V.I.S. — Personal AI Operating System

**Just A Rather Very Intelligent System**

A multilingual, hybrid personal AI operating system in active development. JARVIS is being built to understand natural language, coordinate specialist agents, plan multi-step work, and interact with digital tools under clear user-controlled permissions.

> **Project principle:** Build a dependable assistant that can understand, plan, coordinate and help execute work — not just generate chat responses. Autonomy must remain transparent and appropriately controlled by the user.

<p align="center">
  <strong>Current stage: Phase 1 merged · Phase 2 next</strong><br/>
  Windows · Web · Android (planned) · Cloud (planned)<br/>
  English · Hindi · Bengali, including transliterated and mixed-language input
</p>

---

## Contents

- [Vision](#1-vision)
- [What exists today](#2-what-exists-today)
- [Architecture](#3-architecture)
- [Technology](#4-technology)
- [Repository structure](#5-repository-structure)
- [Run locally](#6-run-locally)
- [Safety and trust model](#7-safety-and-trust-model)
- [Roadmap](#8-roadmap)
- [Current limitations](#9-current-limitations)
- [Development principles](#10-development-principles)

---

## 1. Vision

JARVIS aims to become a unified personal AI layer across a user's digital environment. The long-term system is intended to support:

- **Productivity:** tasks, schedules, reminders, prioritization and follow-ups.
- **Software development:** repository analysis, coding assistance, debugging and development workflows.
- **Research:** information gathering, comparison, analysis and structured reports.
- **Academic support:** explanations, study planning and learning assistance.
- **Communication:** drafting and managing communications, with approval before sending.
- **Monitoring:** user-authorized checks, alerts and recurring workflows.
- **Voice and device interaction:** natural voice conversations and assistance across desktop, web and mobile.
- **Shared family services:** shared resources where appropriate, while keeping individual profiles and private information separated.

The intended experience is multilingual and conversational. JARVIS should understand English, Hindi, Bengali, transliteration and code-switching rather than requiring users to phrase every request in a rigid command format.

These are product goals, not claims that every capability is already implemented.

## 2. What exists today

The current repository contains a working backend foundation and automated tests. The following describes the implementation present in the codebase.

### API and application foundation
- FastAPI application with REST routes under `/api/v1`.
- Health endpoint and WebSocket event endpoint.
- Chat, agent/provider information and approval-related routes.
- Development-gated tool discovery and invocation routes.
- Interactive API documentation through Swagger UI.

### Model providers
- OpenAI API provider integration.
- Local Ollama provider integration.
- Provider selection supporting `auto`, `openai` and `ollama`.
- Environment-based configuration.
- A local-only option intended to prevent cloud fallback for private requests.

OpenAI API usage is billed separately from a ChatGPT subscription. A user must configure their own API key if they want to use the API provider.

### Agent profiles
The agent registry currently defines six specialist profiles:

| Agent profile | Intended responsibility |
|---|---|
| Executive | General coordination and prioritization |
| Developer | Software engineering and debugging |
| Research | Research and analysis |
| Communication | Communication-related work |
| Academic | Study and learning assistance |
| Monitoring | Monitoring and follow-up workflows |

These profiles also have model-backed reasoning handlers with dependency outputs and response-language instructions. They should not yet be understood as six fully independent autonomous agents with complete tool access.

### Language and workflow intelligence
- Language and script detection for English, Bengali and Hindi.
- Heuristic recognition of common transliterated Bengali and Hindi.
- Basic mixed-language handling.
- Response-language instructions.
- Input normalization and intent classification.
- Intent categories for action requests, troubleshooting, creation, research, planning and questions.
- Agent routing.
- LangGraph workflow with a deterministic fallback when LangGraph is unavailable.

Language detection is heuristic and will need further work for robust real-world code-switching and ambiguous input.

### Task planning and coordination
- Structured task and task-plan models.
- Task priorities, statuses and dependency tracking.
- Dependency validation and cycle detection.
- Topological execution batches.
- Deterministic request decomposition into task segments.
- Agent assignment for recognized task types.
- Concurrent execution of independent tasks.
- Dependency-aware scheduling, failure tracking and cancellation of dependent tasks.
- Execution reports.

**Important:** The coordinator's default handler is simulated. It demonstrates orchestration and state management; it does not mean arbitrary real-world actions are already being performed.

### Unified API and execution modes

- `POST /api/v1/chat`: explicit `chat`, `reason` and `simulate` modes.
- `POST /api/v1/tasks/reason`: model-backed reasoning without external actions.
- `POST /api/v1/tasks/simulate`: simulation with approval gates.
- `GET /api/v1/tasks/{plan_id}`: retrieve persisted task plans.
- `GET /api/v1/tools` and `POST /api/v1/tools/{tool_name}/invoke`: discover and invoke registered tools.
- Built-in tools: `utc_time` and `text_statistics`.
- WebSocket task and plan status events; atomic simulation resume claims; offline interrupted-plan recovery.

See [backend API guide](docs/backend-api.md) for details. Reasoning-mode history and approval resume remain outstanding.

### Approvals and permissions
- Persistent approval records.
- Approve/reject decisions.
- Task-linked and tool-linked approvals.
- Risk-based permission evaluation.
- Exact tool and argument matching for tool approvals.
- One-time consumption of approved tool requests.
- Approval-gated task resumption.

### Tool registry, gateway and audit trail
- Tool registration with categories, risk levels and input schemas.
- Duplicate-registration protection.
- Argument validation against a supported JSON Schema subset.
- Canonical argument serialization and SHA-256 argument hashing.
- Server-side approval lookup and verification.
- Tool dispatch for registered handlers.
- Persistent tool-execution audit records.

The gateway is infrastructure for future integrations. The repository does not yet contain a broad set of production-ready tools for email, browser, shell, file management or external services.

### Persistence and testing
- SQLite persistence for messages, task plans, tasks, approvals and tool audit records.
- Database initialization and migration logic.
- Pytest test suite covering core behavior, language handling, workflow intelligence, task planning, decomposition, execution coordination, persistence, permissions, registry and gateway behavior.

**Verified baseline: 132 passing tests (1.45s)** in [Backend CI run #47](https://github.com/axel4u/J.A.R.V.I.S/actions/runs/46917859111), on commit `ee0de60`, merged into main via [PR #1](https://github.com/axel4u/J.A.R.V.I.S/pull/1). This is pre-merge automated verification, not live provider or production validation.

## 3. Architecture

### Current backend foundation

```text
                   USER / CLIENT
                        |
                        v
                   FastAPI API
                        |
             +----------+----------+
             |                     |
             v                     v
       Chat / Workflow        Approval & Tool API
             |                     |
             v                     v
       Language + Intent      Permission Engine
             |                     |
             v                     v
        Agent Routing          Tool Gateway
             |                     |
             v                     v
       AI Provider Layer      Tool Registry
          /                        |
         /                         v
     OpenAI       Ollama       Registered handlers
             |
             v
      Task planning /
      decomposition
             |
             v
     Execution coordinator
      (default simulated)
             |
             v
        SQLite storage
```

The diagram shows the major backend responsibilities, not a claim that every request follows one fully connected autonomous pipeline. Some components are implemented and tested independently and are still being integrated into a complete end-to-end agent workflow.

### Intended long-term system

```text
 Desktop App       Web App        Android App
      \              |               /
       +-------------+--------------+
                     |
               JARVIS API
                     |
          Identity, profiles & context
                     |
             Intelligence layer
                     |
        Specialist agent orchestration
                     |
               Task planner
                     |
          Permission / approval layer
                     |
                Tool gateway
                     |
       +-------------+--------------+
       |             |              |
     Files         Browser      Communication
       |             |              |
       +-------------+--------------+
                     |
          External services & devices
                     |
          Persistent, scoped memory
```

The long-term diagram is a target architecture. Desktop/mobile clients, identity and profile isolation, persistent long-term memory, and most external integrations remain planned work.

## 4. Technology

| Area | Current technology |
|---|---|
| Language | Python |
| API framework | FastAPI |
| Workflow | LangGraph with deterministic fallback |
| Cloud model provider | OpenAI API |
| Local model runtime | Ollama |
| Validation/settings | Pydantic / Pydantic Settings |
| Local persistence | SQLite |
| Real-time channel | WebSockets |
| Automated tests | pytest |
| Version control | Git / GitHub |

### Planned technology directions

The following are candidates for future phases, not dependencies that are all present today:

- Web UI: React or Next.js.
- Mobile: Android application.
- Cloud database: PostgreSQL, potentially through Supabase.
- Notifications: Firebase Cloud Messaging.
- Hosting: free-first cloud services where suitable, with the option to migrate to AWS or another provider.
- Voice: speech recognition, speech synthesis and wake-word support.
- Telephony and meeting support: integrations that respect platform restrictions, consent and applicable laws.

## 5. Repository structure

```text
J.A.R.V.I.S/
├── README.md
├── .gitignore
├── START-HERE-WINDOWS.ps1
├── .github/workflows/backend-ci.yml
├── docs/backend-api.md
└── backend/
    ├── .env.example
    ├── .gitignore
    ├── pyproject.toml
    ├── app/
    │   ├── main.py
    │   ├── config.py
    │   ├── recover.py
    │   ├── agents/
    │   │   ├── executor.py
    │   │   └── registry.py
    │   ├── api/
    │   │   └── routes.py
    │   ├── core/
    │   │   ├── builtin_tools.py
    │   │   ├── approvals.py
    │   │   ├── database.py
    │   │   ├── decomposer.py
    │   │   ├── events.py
    │   │   ├── execution_coordinator.py
    │   │   ├── language.py
    │   │   ├── orchestrator.py
    │   │   ├── permission_engine.py
    │   │   ├── task_planner.py
    │   │   ├── task_service.py
    │   │   ├── tool_gateway.py
    │   │   ├── tool_registry.py
    │   │   └── workflow.py
    │   └── providers/
    │       ├── base.py
    │       ├── ollama_provider.py
    │       ├── openai_provider.py
    │       └── router.py
    └── tests/
        ├── test_agent_executor.py
        ├── test_reasoning_api.py
        ├── test_stabilization.py
        ├── test_task_api.py
        ├── test_tool_api.py
        ├── test_core.py
        ├── test_decomposer.py
        ├── test_execution_coordinator.py
        ├── test_multilingual.py
        ├── test_multilingual_safety.py
        ├── test_permission_engine.py
        ├── test_routing_multilingual.py
        ├── test_task_persistence.py
        ├── test_task_planner.py
        ├── test_task_service.py
        ├── test_tool_gateway.py
        ├── test_tool_registry.py
        └── test_workflow_intelligence.py
```

## 6. Run locally

### Requirements
- Python 3.11 or newer (use a Python version supported by the dependencies).
- Git.
- Ollama for local inference, or an OpenAI API key for cloud inference.

### Clone

```bash
git clone https://github.com/axel4u/J.A.R.V.I.S.git
cd J.A.R.V.I.S
cd backend
```

### Create and activate a virtual environment

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

If Python 3.11 is not installed, use another supported Python version available on your machine.

### Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

### Configure environment

```powershell
Copy-Item .env.example .env
```

Edit `.env` and configure the provider you intend to use. For OpenAI, set your own API key:

```dotenv
OPENAI_API_KEY=your_api_key_here
```

Never commit `.env`, API keys, tokens or other credentials. The API key is managed through the OpenAI Platform and is billed separately from a ChatGPT subscription.

For local inference, install Ollama and pull a model supported by your machine, for example:

```powershell
ollama pull qwen2.5:3b
```

Keep Ollama running while using the local provider.

### Run the API

From the `backend` directory:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Useful local endpoints:

| Purpose | URL |
|---|---|
| Health | http://127.0.0.1:8000/health |
| Swagger API docs | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| WebSocket events | ws://127.0.0.1:8000/ws/events |

### Run tests

```powershell
python -m pytest -q
```

## 7. Safety and trust model

JARVIS is intended to be helpful without silently taking consequential actions.

Design requirements:

1. **Human approval:** sending, publishing, deleting, purchasing, booking, deploying, transferring or otherwise consequential operations require appropriate authorization.
2. **Least privilege:** each tool should receive only the access it needs.
3. **Argument binding:** an approval must apply to the exact tool and arguments the user reviewed, not an altered request.
4. **Auditability:** record tool execution attempts and outcomes.
5. **Transparency:** show what is planned, what is waiting for approval and what actually ran.
6. **Privacy boundaries:** personal and family profiles must have scoped access; one person's private information must not automatically become visible to another.
7. **Human handoff:** users must be able to intervene in important workflows.

The current project is a local development prototype. It is **not yet safe to expose as a public multi-user service**. Authentication, authorization, per-user data isolation, credential scoping, rate limiting, production deployment hardening and security review are still required.

## 8. Roadmap

The roadmap distinguishes completed foundation work from the capabilities we still intend to build.

### Phase 1 — Backend foundation
- [x] FastAPI application and API structure.
- [x] OpenAI and Ollama provider integrations.
- [x] Six specialist agent profiles.
- [x] Language and script detection foundation.
- [x] Intent classification and routing.
- [x] LangGraph workflow foundation and fallback.
- [x] Task planning and dependency validation.
- [x] Deterministic task decomposition.
- [x] Execution coordinator and execution reports.
- [x] SQLite persistence for tasks and approvals.
- [x] Approval and permission infrastructure.
- [x] Tool registry and execution gateway.
- [x] Tool execution audit infrastructure.
- [x] Automated tests for core modules.
- [x] Unified API, deterministic built-in tools and model-backed reasoning handlers.
- [x] Persistent reasoning results and lifecycle events.
- [x] Development-only security boundary, atomic simulation resume and manual recovery.
- [x] Re-run and record full automated suite: 132 passing tests before merge.
- [x] Merge local-development foundation into main.
- [ ] Live provider smoke tests and production authentication (remaining release gates).

### Phase 2 — Agentic intelligence (next)
- [ ] Connect task decomposition to model-assisted planning.
- [ ] Connect agent profiles to real agent execution loops.
- [ ] Implement a small, safe set of real tool handlers.
- [ ] Add per-tool allowlists and scoped credentials.
- [ ] Add idempotency, timeouts, retries and recovery.
- [ ] Improve observability and integration testing.
- [ ] Improve multilingual intent understanding and clarification.

### Phase 3 — Web dashboard
- [ ] Chat interface.
- [ ] Agent and task activity views.
- [ ] Approval inbox.
- [ ] Conversation history.
- [ ] Provider/model settings.
- [ ] Live event updates and system status.

### Phase 4 — Voice and desktop
- [ ] Speech-to-text and text-to-speech.
- [ ] Wake-word and hands-free interaction.
- [ ] Windows desktop client.
- [ ] Controlled desktop and local workflow integrations.

### Phase 5 — Mobile and multi-device
- [ ] Android client.
- [ ] Secure device registration.
- [ ] Cross-device conversation and task sync.
- [ ] Push notifications.
- [ ] Device-specific permissions.

### Phase 6 — Cloud and multi-user foundation
- [ ] Cloud deployment.
- [ ] Authentication and secure sessions.
- [ ] PostgreSQL or equivalent managed persistence.
- [ ] Per-user data isolation.
- [ ] Secrets management, backups and monitoring.
- [ ] Background jobs and reliable scheduling.
- [ ] Deployment and recovery procedures.

### Phase 7 — Advanced personal assistant
- [ ] Long-term contextual memory with user controls.
- [ ] Proactive reminders and monitoring.
- [ ] Research and development workflows.
- [ ] Meeting assistance and summaries.
- [ ] Supported AI-assisted call workflows with disclosure, consent and human handoff.
- [ ] Family profiles and shared services with privacy boundaries.
- [ ] Approved booking and purchasing workflows.

## 9. Current limitations

The following are not yet complete:

- A finished web, desktop or mobile interface.
- Voice input, speech output and wake-word support.
- A complete autonomous multi-agent execution loop.
- A broad collection of working real-world tool integrations.
- Production authentication and multi-user authorization.
- Production cloud deployment.
- A complete long-term memory system.
- Family profile isolation and shared-service permissions.
- Operational meeting, telephony or call-agent capabilities.
- Production-grade proactive monitoring.

The default execution handler is simulated. Approval and gateway infrastructure exists, but it does not mean the system can already send emails, control arbitrary applications, browse autonomously or execute arbitrary shell commands.

## 10. Development principles

- Build incrementally and keep modules independently testable.
- Preserve working behavior when adding new capabilities.
- Write tests for new functionality and regression cases.
- Never treat model output as authorization.
- Validate tool inputs at the execution boundary.
- Keep secrets and local runtime data out of version control.
- Document architectural decisions and known limitations.
- Do not describe planned features as implemented features.

---

## Repository

**GitHub:** https://github.com/axel4u/J.A.R.V.I.S  
**Default branch:** `main`  
**Current milestone:** Phase 1 merged; Phase 2 — Agentic Intelligence next

**J.A.R.V.I.S. — More than a chatbot. A foundation for a personal AI operating system.**


## Phase 2 — Intelligence engine (draft, verification pending)

Implemented on the Phase 2 development branch: model-assisted planning, automatic routing, bounded JSON tool calls, conversation history, read-only workspace inspection, local code review, public GitHub metadata and commit-specific source retrieval, supplied-evidence research and deterministic response aggregation.

New API paths (prefix /api/v1):
- POST /tasks/tools
- GET and DELETE /conversations/{session_id}/history
- GET /workspace/files and /workspace/read
- POST /workspace/review
- GET /integrations/github/{owner}/{repo} and /integrations/github/{owner}/{repo}/source
- POST /research/evidence

Workspace access requires JARVIS_WORKSPACE_ROOT in the process environment. Use only a trusted directory. Local model workflows require a trusted Ollama endpoint. Public GitHub lookups require network access. Conversation IDs are not authentication. Research verifies quote matches, not factual entailment. No autonomous web search, repository writes or shell execution is included.

Phase 2 remains unverified until CI succeeds; live model and network integration checks are separate. See [draft PR #2](https://github.com/axel4u/J.A.R.V.I.S/pull/2).

## Phase 3 frontend integration (unreleased)

The React/TypeScript frontend is developed in [PR #3](https://github.com/axel4u/J.A.R.V.I.S/pull/3), targeting the Phase 2 branch. See its [installation and verification guide](https://github.com/axel4u/J.A.R.V.I.S/blob/development/phase-3-frontend/frontend/README.md). Phase 2 and Phase 3 are not released until mergeability, backend tests, frontend build and integration checks are confirmed. The previously verified 132-test Phase 1 result does not certify later changes. Live inference and browser workflows require additional validation. Keep development services on loopback; no production authentication is available.
