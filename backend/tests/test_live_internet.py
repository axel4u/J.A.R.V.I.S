import asyncio
import pytest
from app.core import live_internet as live

@pytest.mark.parametrize("query,kind", [
    ("Barcelona vs Atletico Madrid live score", "sports"),
    ("আজকের আবহাওয়া", "weather"),
    ("आज का मौसम", "weather"),
    ("latest news in India", "news"),
    ("search the web for Python", "web"),
    ("Explain recursion", None),
])
def test_classification(query, kind):
    assert live.classify_live(query) == kind

@pytest.mark.parametrize("url", ["javascript:alert(1)", "http://example.com",
    "https://user:password@example.com", "https://example.com/\n", None])
def test_reject_unsafe_source(url):
    assert live.source_url(url) is None

def test_consent_denied(monkeypatch):
    monkeypatch.setenv("JARVIS_INTERNET_ENABLED", "1")
    with pytest.raises(PermissionError):
        asyncio.run(live.retrieve("weather", "weather", consent=False))
    with pytest.raises(PermissionError):
        asyncio.run(live.retrieve("weather", "weather", consent=True, local_only=True))

def test_sources_are_attributed():
    text = live.render_sources({"retrieved_at": "2026-12-03T00:00:00Z",
        "sources": [{"id": 1, "title": "Example", "excerpt": "Reported score",
                     "url": "https://example.com/report"}]})
    assert "[1]" in text
    assert "https://example.com/report" in text
    assert "not a verified live feed" in text
