from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router
from app.config import get_settings
from fastapi import Request
from fastapi.responses import JSONResponse
from app.core.events import event_hub

app = FastAPI(title="JARVIS API", version="0.2.0", description="Hybrid personal AI operating system")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://tauri.localhost"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)
app.include_router(router)
from app.api.voice import router as voice_router
app.include_router(voice_router)

# Until authentication is implemented, fail closed outside development.
@app.middleware("http")
async def development_boundary(request: Request, call_next):
    if request.url.path != "/health" and get_settings().app_env != "development":
        return JSONResponse({"detail": "API disabled outside development"}, status_code=403)
    origin = request.headers.get("origin")
    if origin and origin not in {"http://localhost:3000", "http://127.0.0.1:3000", "http://tauri.localhost"}:
        return JSONResponse({"detail": "Origin not allowed"}, status_code=403)
    return await call_next(request)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "jarvis-api", "version": "0.2.0"}

@app.websocket("/ws/events")
async def websocket_events(websocket: WebSocket):
    if get_settings().app_env != "development":
        await websocket.close(code=1008)
        return
    origin = websocket.headers.get("origin")
    if origin and origin not in {"http://localhost:3000", "http://127.0.0.1:3000", "http://tauri.localhost"}:
        await websocket.close(code=1008)
        return
    await event_hub.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        event_hub.disconnect(websocket)
