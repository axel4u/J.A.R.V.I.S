"""Loopback integration smoke test; no external model calls."""
import json
import time
import urllib.request
import uuid
import asyncio
import websockets

BASE = "http://127.0.0.1:3000"
def request(path, method="GET"):
    with urllib.request.urlopen(urllib.request.Request(BASE + path, method=method), timeout=5) as response:
        return json.load(response)

for attempt in range(60):
    try:
        assert request("/health")["status"] == "ok"
        break
    except (OSError, ValueError):
        time.sleep(1)
else:
    raise RuntimeError("Services did not become ready")

assert len(request("/api/v1/agents")["agents"]) == 6
assert isinstance(request("/api/v1/providers"), dict)
session = str(uuid.uuid4())
path = f"/api/v1/conversations/{session}/history"
assert request(path)["messages"] == []
assert request(path, "DELETE")["deleted_messages"] == 0

async def check_socket():
    async with websockets.connect("ws://127.0.0.1:3000/ws/events", origin=BASE, open_timeout=5):
        pass

asyncio.run(check_socket())
print("Proxy health, agent registry, providers, memory GET/DELETE and WebSocket handshake passed")
