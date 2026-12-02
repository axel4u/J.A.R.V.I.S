import asyncio
from fastapi import WebSocket

class EventHub:
    def __init__(self):
        self.clients: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.clients.add(websocket)

    def disconnect(self, websocket: WebSocket):
        self.clients.discard(websocket)

    async def publish(self, event: dict):
        stale = []
        for client in tuple(self.clients):
            try:
                await asyncio.wait_for(client.send_json(event), timeout=1)
            except Exception:
                stale.append(client)
        for client in stale:
            self.disconnect(client)

event_hub = EventHub()
