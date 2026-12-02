import asyncio
import json
import pytest
from types import SimpleNamespace
from app.core import live_feeds as f
from app.core.grounded_selection import validate_selection

@pytest.fixture(autouse=True)
def config(monkeypatch):
    monkeypatch.setattr(f,"get_settings",lambda:SimpleNamespace(local_only=False))
    monkeypatch.setenv("JARVIS_INTERNET_ENABLED","1")
    monkeypatch.setattr(f,"_usage",{})

@pytest.mark.parametrize("query",["weather in Kolkata","কলকাতার আবহাওয়া","कोलकाता का मौसम"])
def test_weather(query,monkeypatch):
    async def fetch(url,params=None,**kwargs):
        if url==f.GEO:
            assert params["name"]=="Kolkata"
            return {"results":[{"name":"Kolkata","country":"India","latitude":22.5,"longitude":88.3}]}
        assert params["forecast_days"]==3
        return {"current":{"temperature_2m":25,"relative_humidity_2m":60,"wind_speed_10m":10,"time":"2026-12-03T10:00"},"daily":{"time":["2026-12-04"],"temperature_2m_min":[20],"temperature_2m_max":[28],"precipitation_probability_max":[10]}}
    monkeypatch.setattr(f,"fetch_json",fetch)
    result=asyncio.run(f.answer_feed(query,"weather",consent=True))
    assert "Kolkata" in result and "\n2026-12-04: 20–28" in result

def test_football(monkeypatch):
    monkeypatch.setenv("FOOTBALL_DATA_API_KEY","fake")
    async def fetch(url,**kwargs):
        assert url==f.FOOTBALL
        return {"matches":[{"homeTeam":{"name":"Arsenal FC"},"awayTeam":{"name":"Liverpool FC"},"score":{"fullTime":{"home":2,"away":1}},"status":"FINISHED","utcDate":"2026-12-03"}]}
    monkeypatch.setattr(f,"fetch_json",fetch)
    assert "2–1" in asyncio.run(f.answer_feed("আর্সেনাল vs লিভারপুল","sports",consent=True))

def test_quota():
    for _ in range(5):
        f.reserve("football",now=100)
    with pytest.raises(RuntimeError):
        f.reserve("football",now=101)
    f.reserve("football",now=160)
    f.reserve("weather",now=101)

def test_grounding():
    sources=[{"id":1,"excerpt":"The reported score was two to one.","url":"https://example.org"}]
    assert validate_selection(json.dumps([{"id":1,"quote":sources[0]["excerpt"]}]),sources)
    for row in [{"id":2,"quote":sources[0]["excerpt"]},{"id":1,"quote":"The reported score was three to one."},{"id":1,"quote":sources[0]["excerpt"],"url":"https://fake.org"}]:
        with pytest.raises(ValueError):
            validate_selection(json.dumps([row]),sources)
