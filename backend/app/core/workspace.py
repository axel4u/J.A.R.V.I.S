"""Explicit local workspace access. No writes or shell execution."""
import os
from pathlib import Path

ALLOWED_SUFFIXES = {".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".kt", ".md", ".txt", ".css", ".html"}
MAX_BYTES = 32768
MAX_ENTRIES = 100
BLOCKED = {".git", ".env", "node_modules", ".venv", "secrets", "credentials", "__pycache__"}


def resolve_workspace_path(relative="."):
    configured = os.environ.get("JARVIS_WORKSPACE_ROOT")
    if not configured:
        raise ValueError("Workspace access is disabled")
    root = Path(configured).resolve(strict=True)
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("Invalid workspace path")
    current = root
    for part in path.parts:
        if part.startswith(".") or part.lower() in BLOCKED:
            raise ValueError("Restricted workspace path")
        current = current / part
        if current.is_symlink():
            raise ValueError("Symbolic links are not supported")
    target = current.resolve(strict=True)
    if not target.is_relative_to(root):
        raise ValueError("Path outside workspace")
    return target


def list_workspace(relative="."):
    directory = resolve_workspace_path(relative)
    if not directory.is_dir():
        raise ValueError("Expected a directory")
    entries = []
    for item in directory.iterdir():
        if item.name.startswith(".") or item.name.lower() in BLOCKED or item.is_symlink():
            continue
        if item.is_dir() or (item.is_file() and item.suffix.lower() in ALLOWED_SUFFIXES):
            entries.append({"name": item.name, "directory": item.is_dir()})
        if len(entries) >= MAX_ENTRIES:
            break
    return sorted(entries, key=lambda item: item["name"])


def read_workspace_file(relative):
    target = resolve_workspace_path(relative)
    if not target.is_file() or target.suffix.lower() not in ALLOWED_SUFFIXES:
        raise ValueError("Unsupported file type")
    with target.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("File exceeds workspace size limit")
    return data.decode("utf-8")
