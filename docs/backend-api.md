# JARVIS backend API

Development branch: development/phase-1-foundation.

## Local setup

From backend, using Python 3.11:

    python -m pip install -e ".[dev]"
    python -m pytest -q
    python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

Copy .env.example to .env and configure an available model. Do not commit credentials.

Interactive API documentation: http://127.0.0.1:8000/docs

## Chat

POST /api/v1/chat accepts message, conversation_id, provider (auto/openai/ollama),
local_only, response_language (auto/english/hindi/bengali), and mode
(chat/reason/simulate). Default mode is chat. Response shapes differ by mode.
Local-only forces the configured Ollama provider; configure it on a trusted local host.

## Tasks

- POST /api/v1/tasks/simulate: persisted simulation, no external actions.
- POST /api/v1/tasks/reason: model-backed reasoning, development only.
- GET /api/v1/tasks/{plan_id}: persisted plan, development only.

Reasoning mode does not yet maintain conversation history or resume blocked tasks.
Simulation approvals cannot authorize real-world tool execution.

## Tools

- GET /api/v1/tools: discover registered tools.
- POST /api/v1/tools/{tool_name}/invoke: arguments object and optional approval_id.

Both endpoints require APP_ENV=development. Built-ins: utc_time and text_statistics.
The gateway validates arguments, checks permission and records audit results.

## Events

WebSocket /ws/events emits task.state and plan.state events for reasoning workflows.
Events contain identifiers and status, not generated task text.

## Security and verification

This is a local development API, not a production service. Authentication,
authorization, per-user isolation, WebSocket access controls, recovery of interrupted
plans and concurrency-safe simulation resume remain outstanding. Do not expose
the service publicly. SQLite contains conversation and task data.

CI configuration and regression tests are committed; passing results must be
confirmed before merge. No live provider verification is implied by mock tests.
