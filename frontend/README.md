# JARVIS Neural Interface

Development preview: React, TypeScript, Vite and Canvas. Eight workspaces cover chat, conversations, agents, tasks, approvals, developer tools, research and settings. Phase 2 backend required for workspace, research and server memory APIs.

## Local installation

Install Python 3.11+, Node.js 22 and optionally Ollama. Use a checkout containing both Phase 2 and Phase 3 changes.

Terminal 1 (from repository root):

```sh
cd backend
python -m venv .venv
```

Activate with `.venv\Scripts\Activate.ps1` on Windows PowerShell or `source .venv/bin/activate` on Linux/macOS. Then:

```sh
python -m pip install -e ".[dev]"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Configure backend environment using backend/.env.example. For local inference, install the configured Ollama model and start Ollama. Keep API keys server-side.

Terminal 2 (from repository root):

```sh
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:3000. Vite proxies HTTP and WebSocket requests to port 8000. Keep both services on loopback; authentication is not implemented.

## Verification

Run `python -m pytest` in backend and `npm run build` in frontend. With both servers running and the backend Python environment active, run `python frontend/tests/integration_smoke.py` from the repository root. Use a disposable database for tests.

The smoke test covers health, agents, provider configuration, empty memory retrieval/deletion and WebSocket handshake. It does not verify live model inference, browser interactions, task execution or approval flows. Release requires passing CI and further runtime checks.

## Privacy and limitations

Browser archive and preferences are unencrypted. Local-only chat routes to the configured Ollama endpoint; it is not a network firewall. Approval decisions do not automatically execute external actions. Developer review is read-only; research verifies supplied quotations, not factual truth. Voice, cloud deployment and cross-device synchronization are not implemented. Do not expose this development service publicly.
