import pytest
from app.core.workspace import list_workspace, read_workspace_file

@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    (tmp_path / "main.py").write_text("print('hello')", encoding="utf-8")
    (tmp_path / ".env").write_text("secret", encoding="utf-8")
    return tmp_path

def test_read_and_list(workspace):
    assert read_workspace_file("main.py") == "print('hello')"
    assert list_workspace() == [{"name": "main.py", "directory": False}]

@pytest.mark.parametrize("path", ["../main.py", ".env", "/etc/passwd"])
def test_restricted_paths(workspace, path):
    with pytest.raises(ValueError):
        read_workspace_file(path)

def test_large_file(workspace):
    (workspace / "large.txt").write_text("x" * 32769)
    with pytest.raises(ValueError):
        read_workspace_file("large.txt")

def test_disabled(monkeypatch):
    monkeypatch.delenv("JARVIS_WORKSPACE_ROOT", raising=False)
    with pytest.raises(ValueError):
        list_workspace()

def test_symlink(workspace):
    (workspace / "link.py").symlink_to(workspace / "main.py")
    with pytest.raises(ValueError):
        read_workspace_file("link.py")
