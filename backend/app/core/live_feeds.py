import asyncio
import json
import math
import time
from collections import deque
from threading import Lock
import os
import re
import unicodedata
from datetime import datetime, timezone
import httpx
from app.config import get_settings

GEO = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER = "https://api.open-meteo.com/v1/forecast"
FOOTBALL = "https://api.football-data.org/v4/matches"
ENDPOINTS = {GEO, WEATHER, FOOTBALL}

_budget_lock = Lock()
_usage = {}
LIMITS = {"weather": (20, 200), "football": (5, 100)}

def reserve(kind, now=None):
    now = time.monotonic() if now is None else now
    minute, day = LIMITS[kind]
    with _budget_lock:
        q = _usage.setdefault(kind, deque())
        while q and q[0] <= now-86400:
            q.popleft()
        if len(q)>=day or sum(t>now-60 for t in q)>=minute:
            raise RuntimeError("Feed request budget exhausted")
        q.append(now)

async def fetch_json(url, params=None, *, token=None, transport=None):
    if url not in ENDPOINTS or (token and url != FOOTBALL):
        raise ValueError("Endpoint not allowed")
    reserve('football' if url == FOOTBALL else 'weather')
    try:
        async with asyncio.timeout(15):
            async with httpx.AsyncClient(timeout=10, follow_redirects=False, trust_env=False, transport=transport) as client:
                async with client.stream("GET", url, params=params,
                    headers={"X-Auth-Token": token} if token else {}) as response:
                    response.raise_for_status()
                    body = bytearray()
                    async for chunk in response.aiter_bytes():
                        if len(body)+len(chunk)>512000:
                            raise RuntimeError("Feed response too large")
                        body.extend(chunk)
        data = json.loads(body)
        if not isinstance(data, dict):
            raise ValueError("Invalid response")
        return data
    except (httpx.HTTPError, TimeoutError, ValueError):
        raise RuntimeError("Feed unavailable") from None

def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(c))

ALIASES = {
    "barcelona": ("barcelona", "বার্সেলোনা", "बार्सिलोना"),
    "atletico madrid": ("atletico madrid", "atletico de madrid", "আতলেতিকো মাদ্রিদ", "एटलेटिको मैड्रिड"),
    "arsenal": ("arsenal", "আর্সেনাল", "आर्सेनल"),
    "liverpool": ("liverpool", "লিভারপুল", "लिवरपूल"),
    "chelsea": ("chelsea", "চেলসি", "चेल्सी"),
    "manchester united": ("manchester united", "ম্যানচেস্টার ইউনাইটেড", "मैनचेस्टर यूनाइटेड"),
    "manchester city": ("manchester city", "ম্যানচেস্টার সিটি", "मैनचेस्टर सिटी"),
    "bayern munich": ("bayern munich", "bayern münchen", "বায়ার্ন মিউনিখ", "बायर्न म्यूनिख"),
    "juventus": ("juventus", "জুভেন্টাস", "युवेंटस"),
    "paris saint germain": ("paris saint-germain", "paris saint germain", "psg", "পিএসজি", "पीएसजी"),
    "real madrid": ("real madrid", "রিয়াল মাদ্রিদ", "रियल मैड्रिड"),
}

def teams(query):
    q = normalize(query)
    return {name for name, aliases in ALIASES.items() if any(
        re.search(r"(?<!\w)"+re.escape(normalize(alias))+r"(?!\w)", q) for alias in aliases)}

def clarify(language, kind):
    return {
        "bengali": {"weather": "কোন শহরের আবহাওয়া জানতে চান? শহর ও দেশের নাম বলুন।", "sports": "দয়া করে দুই দলের সঠিক নাম বলুন।"},
        "hindi": {"weather": "किस शहर का मौसम जानना चाहते हैं? शहर और देश बताएं।", "sports": "कृपया दोनों टीमों के सही नाम बताएं।"},
    }.get(language, {}).get(kind, "Please specify the city and country." if kind=="weather" else "Please confirm the exact names of both teams.")

async def answer_feed(query, kind, *, consent, local_only=False, language="english"):
    if not consent or local_only or get_settings().local_only or os.getenv("JARVIS_INTERNET_ENABLED")!="1":
        raise PermissionError("Internet disabled")
    stamp = datetime.now(timezone.utc).isoformat()
    if kind=="weather":
        match = re.search(r"(?:weather|forecast)\s+(?:in|for)\s+([^?]+)", query, re.I)
        if not match:
            match = re.search(r"^(.+?)(?:ের|র)\s+আবহাও(?:য়া|য়া)", query) or re.search(r"^(.+?)\s+(?:का|में)\s+मौसम", query)
        if not match:
            return clarify(language, kind)
        city = match.group(1).strip()
        city = re.sub(r"\s+(?:today|tomorrow|this week)$", "", city, flags=re.I)
        city = {"কলকাতা":"Kolkata","চেন্নাই":"Chennai","ঢাকা":"Dhaka","कोलकाता":"Kolkata","चेन्नई":"Chennai","दिल्ली":"Delhi"}.get(city,city)
        city, _, country = city.partition(",")
        city=city.strip()
        if not 1<=len(city)<=100:
            return clarify(language, kind)
        places = (await fetch_json(GEO, {"name":city,"count":5,"language":"en"})).get("results", [])
        if country.strip():
            places=[p for p in places if country.strip().casefold() in {str(p.get("country","")).casefold(),str(p.get("country_code","")).casefold()}]
        if len(places)!=1:
            names = [str(p.get("name",""))+", "+str(p.get("admin1",""))+", "+str(p.get("country","")) for p in places[:5]]
            return clarify(language, kind)+" "+ "; ".join(names)
        p=places[0]
        lat,lon=float(p["latitude"]),float(p["longitude"])
        if not math.isfinite(lat) or not math.isfinite(lon) or abs(lat)>90 or abs(lon)>180:
            raise ValueError("Invalid coordinates")
        data=await fetch_json(WEATHER, {"latitude":lat,"longitude":lon,"current":"temperature_2m,relative_humidity_2m,wind_speed_10m","timezone":"auto","forecast_days":3,"daily":"temperature_2m_min,temperature_2m_max,precipitation_probability_max"})
        c=data["current"]
        daily=data.get("daily",{})
        forecast=[]
        for day, low, high, rain in zip(daily.get("time",[])[:3],daily.get("temperature_2m_min",[])[:3],daily.get("temperature_2m_max",[])[:3],daily.get("precipitation_probability_max",[])[:3]):
            forecast.append(f"{day}: {low}–{high} °C; maximum precipitation probability {rain}%")
        return "\n".join([f'{p["name"]}, {p.get("country","")}: {c["temperature_2m"]} °C; humidity {c["relative_humidity_2m"]}%; wind {c["wind_speed_10m"]} km/h. Model time: {c["time"]} ({data.get("timezone","unknown")}). Retrieved {stamp}. [1] Weather data by Open-Meteo https://open-meteo.com/ (CC BY 4.0; formatted from API data).', *forecast, 'https://creativecommons.org/licenses/by/4.0/'])
    if kind=="sports":
        wanted=teams(query)
        if len(wanted)!=2:
            return clarify(language, kind)
        token=os.getenv("FOOTBALL_DATA_API_KEY","").strip()
        if not token:
            raise RuntimeError("Football provider not configured")
        data=await fetch_json(FOOTBALL, token=token)
        rows=[]
        for m in data.get("matches",[])[:200]:
            home,away=m["homeTeam"]["name"],m["awayTeam"]["name"]
            if teams(home+" "+away)!=wanted:
                continue
            score=m["score"]["fullTime"]
            rows.append(f'{home} vs {away}: {score["home"]}–{score["away"]}; status {m["status"]}; kickoff {m["utcDate"]}; updated {m.get("lastUpdated","unknown")}.')
        return ("\n".join(rows) if rows else "No matching fixture in the provider response. No score confirmed.")+f" Retrieved {stamp}. [1] https://www.football-data.org/ (coverage and update delays depend on plan)."
    raise ValueError("Unsupported feed")
