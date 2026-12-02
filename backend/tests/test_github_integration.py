import httpx
import pytest
from app.integrations import github

@pytest.mark.parametrize("owner,repo", [("../x","repo"), ("a",".."), ("a","x?y"), ("https://x","repo")])
def test_invalid_identifier(owner, repo):
    with pytest.raises(ValueError):
        github.repository_path(owner, repo)

@pytest.mark.asyncio
async def test_public_metadata(monkeypatch):
    original = httpx.AsyncClient
    def handler(request):
        assert str(request.url) == "https://api.github.com/repos/axel4u/J.A.R.V.I.S"
        assert "authorization" not in request.headers
        return httpx.Response(200, json={"private": False, "full_name": "axel4u/J.A.R.V.I.S", "default_branch": "main"})
    monkeypatch.setattr(github.httpx, "AsyncClient", lambda **kwargs: original(
        **kwargs, transport=httpx.MockTransport(handler)))
    result = await github.repository_metadata("axel4u", "J.A.R.V.I.S")
    assert result["default_branch"] == "main"
    assert result["access"] == "public_read_only"

@pytest.mark.asyncio
async def test_rate_limit(monkeypatch):
    original = httpx.AsyncClient
    monkeypatch.setattr(github.httpx, "AsyncClient", lambda **kwargs: original(
        **kwargs, transport=httpx.MockTransport(lambda request: httpx.Response(403))))
    with pytest.raises(RuntimeError):
        await github.repository_metadata("axel4u", "J.A.R.V.I.S")
