from typing import Protocol

class ChatProvider(Protocol):
    name: str
    async def generate(self, system_prompt: str, messages: list[dict]) -> str: ...
