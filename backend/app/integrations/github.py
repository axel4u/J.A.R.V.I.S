"""Explicit public GitHub lookups; no credentials or write operations."""
import re
import httpx

NAME = re.compile(r"[A-Za-z0-9_.-]{1,100}", re.ASCII)

def repository_path(owner: str, repo: str) -> str:
    for value in (owner, repo):
        if not NAME.fullmatch(value) or value in {".", ".."}:
            raise ValueError("Invalid repository identifier")
    return f"/repos/{owner}/{repo}"

async def repository_metadata(owner: str, repo: str) -> dict:
    path = repository_path(owner, repo)
    try:
        async with httpx.AsyncClient(
            base_url="https://api.github.com", timeout=15,
            follow_redirects=False, trust_env=False,
            headers={"Accept": "application/vnd.github+json",
                     "X-GitHub-Api-Version": "2022-11-28",
                     "User-Agent": "JARVIS-local-development"},
        ) as client:
            response = await client.get(path)
            response.raise_for_status()
            data = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise RuntimeError("GitHub repository lookup failed") from exc
    if not isinstance(data, dict) or data.get("private") is not False:
        raise RuntimeError("Public repository metadata unavailable")
    fields = ("full_name", "description", "html_url", "default_branch",
              "language", "stargazers_count", "forks_count", "open_issues_count",
              "archived", "updated_at")
    return {**{key: data.get(key) for key in fields},
            "source": "GitHub API", "access": "public_read_only"}
