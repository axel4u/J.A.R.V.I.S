# JARVIS OS — Phase 1 Hybrid Core

A runnable Phase 1 foundation for a multi-platform, human-approved personal AI system.

## Included
- FastAPI backend shared by future web, Windows and Android clients.
- Hybrid provider layer: OpenAI Responses API + local Ollama `/api/chat`.
- Routing policy: `auto`, `openai`, `ollama`; `local_only` prevents cloud fallback.
- Six specialist agent profiles and intent routing.
- Multilingual text support: Bengali, Hindi, English, Hinglish and Banglish-aware response instructions; explicit Bengali/Hindi/English response preference.
- LangGraph routing workflow, with a deterministic fallback if LangGraph is not installed.
- SQLite conversation history and approval queue.
- Approval-gated side-effect requests. Approving currently records authorization only; it does not execute an action.
- Health and provider diagnostics endpoints.
- Automated tests.

## Requirements
Python 3.11 or newer.

## Windows PowerShell setup
```powershell
cd backend
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
Copy-Item .env.example .env
```

### Local model setup
1. Install Ollama from https://ollama.com/download/windows
2. In PowerShell, pull a model suitable for your machine:
```powershell
ollama pull qwen2.5:3b
```
3. Keep Ollama running. Its local API normally listens on `http://localhost:11434`.

Your laptop has 16 GB RAM, so start with a 3B or 4B quantized model rather than a large model. Actual speed depends on available GPU VRAM and quantization.

### Cloud model setup
Create an API key in the OpenAI Platform, then add it to `backend/.env` as `OPENAI_API_KEY`. Never paste it into chat, source code, GitHub, or screenshots. API usage is billed separately from a ChatGPT subscription.

Set `OPENAI_MODEL` to a model available to your API project. The default is configurable and is not a promise of account access.

## Configure `.env`
```dotenv
APP_ENV=development
DATABASE_PATH=./data/jarvis.db
DEFAULT_PROVIDER=auto
LOCAL_ONLY=false
OPENAI_API_KEY=
OPENAI_MODEL=gpt-6.2-astra
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:3b
REQUEST_TIMEOUT_SECONDS=90
```

`auto` chooses OpenAI when a key is configured, otherwise Ollama. If local-only mode is enabled, JARVIS will never send the request to OpenAI. If the selected provider is unavailable, the API returns a clear error instead of silently sending private data elsewhere.

## Run
```powershell
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/docs

## Test
```powershell
pytest -q
```

## API examples
```powershell
Invoke-RestMethod http://127.0.0.1:8000/health

$body = @{ message = "Help me plan my study tasks"; local_only = $true } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/chat -ContentType "application/json" -Body $body
# Optional: include response_language = "bengali", "hindi", "english", or "auto"

Invoke-RestMethod http://127.0.0.1:8000/api/v1/agents
Invoke-RestMethod http://127.0.0.1:8000/api/v1/approvals
```

## Safety boundary
- Chat/research/planning can run without an approval.
- Requests that appear to send, publish, delete, modify, purchase, book, deploy or push create a pending approval.
- Approval records a decision only. There is deliberately no general-purpose shell, browser, email-send or filesystem execution tool in Phase 1.
- Before adding execution tools, implement per-tool allowlists, scoped credentials, audit events, idempotency, timeouts and a second confirmation for high-impact actions.

## Phase 1 scope / not yet implemented
Voice, wake word, Android app, Windows desktop shell, push notifications, OAuth integrations, real tool execution, Postgres/Redis production storage and cloud deployment are later phases. SQLite is used for local development.
