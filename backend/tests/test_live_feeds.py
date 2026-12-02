import asyncio
import httpx
import pytest
from app.core import live_feeds as f

def test_team_names():
    assert f.teams("Barcelona vs Atlético Madrid")=={"barcelona","atletico madrid"}
    assert f.teams("Barcelona vs Eftico Madrid")=={"barcelona"}
    assert f.teams("বার্সেলোনা vs রিয়াল মাদ্রিদ")=={"barcelona","real madrid"}

def test_no_arbitrary_endpoint():
    with pytest.raises(ValueError):
        asyncio.run(f.fetch_json("http://127.0.0.1/"))
    with pytest.raises(ValueError):
        asyncio.run(f.fetch_json(f.GEO, token="secret"))

def test_redirect_not_followed():
    calls=[]
    def handler(request):
        calls.append(request)
        return httpx.Response(302,headers={"Location":"https://example.org/"})
    with pytest.raises(RuntimeError):
        asyncio.run(f.fetch_json(f.FOOTBALL, token="test", transport=httpx.MockTransport(handler)))
    assert len(calls)==1
    assert calls[0].url.host=="api.football-data.org"

def test_bounded_response():
    with pytest.raises(RuntimeError):
        asyncio.run(f.fetch_json(f.GEO, transport=httpx.MockTransport(lambda r:httpx.Response(200,content=b"x"*512001))))

def test_weather_no_credentials():
    def handler(request):
        assert request.url.host=="api.open-meteo.com"
        assert "X-Auth-Token" not in request.headers
        return httpx.Response(200,json={"current":{"temperature_2m":25}})
    assert asyncio.run(f.fetch_json(f.WEATHER,transport=httpx.MockTransport(handler)))["current"]["temperature_2m"]==25

def test_privacy():
    with pytest.raises(PermissionError):
        asyncio.run(f.answer_feed("weather in Chennai","weather",consent=False))
