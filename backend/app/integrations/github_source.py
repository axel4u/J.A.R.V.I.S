"""Read public source files at immutable Git commit references."""
import base64
import re
from urllib.parse import quote
import httpx
from app.integrations.github import repository_path

MAX_BYTES = 32768

async def fetch_source(owner: str, repo: str, path: str, commit: str):
    base = repository_path(owner, repo)
    if not re.fullmatch(r"[0-9a-fA-F]{40}", commit):
        raise ValueError("A full commit SHA is required")
    parts = path.split("/")
    if len(path) > 1024 or any(not p or p.startswith(".") or "\\" in p for p in parts):
        raise ValueError("Invalid source path")
    try:
        async with httpx.AsyncClient(base_url="https://api.github.com",
            timeout=15, follow_redirects=False, trust_env=False,
            headers={"Accept": "application/vnd.github+json", "User-Agent": "JARVIS-local-development"}) as client:
            response = await client.get(base + "/contents/" + quote(path, safe="/"), params={"ref": commit})
            response.raise_for_status()
            data = response.json()
        if not isinstance(data, dict) or data.get("type") != "file" or data.get("encoding") != "base64":
            raise ValueError("Unsupported source response")
        if not isinstance(data.get("size"), int) or not 0 <= data["size"] <= MAX_BYTES:
            raise ValueError("Source exceeds size limit")
        encoded = data.get("content", "")
        if not isinstance(encoded, str) or len(encoded) > 50000:
            raise ValueError("Invalid source encoding")
        raw = base64.b64decode("".join(encoded.split()), validate=True)
        if len(raw) != data["size"] or len(raw) > MAX_BYTES:
            raise ValueError("Invalid source size")
        return {"content": raw.decode("utf-8"), "path": path, "commit": commit,
                "source_url": f"https://github.com/{owner}/{repo}/blob/{commit}/{quote(path, safe='/')}"}
    except (httpx.HTTPError, ValueError) as exc:
        raise RuntimeError("GitHub source unavailable") from exc
