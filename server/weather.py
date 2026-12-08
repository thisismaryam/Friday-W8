"""get_weather: the real outside API, Open-Meteo (free, no key, non-commercial use).

The Week 8 lab lab-s2v2-weather built get_weather(lat, lon, fetch, now, cache) against a pretend fetch that answers
(status, headers, body_text). fetch() below is the real one, in that same shape, so your lab code drops straight in.
"""
import json
import urllib.error
import urllib.request
from urllib.parse import urlencode

BASE = "https://api.open-meteo.com/v1/forecast"
CACHE_SECONDS = 300      # five minutes: Lisbon's weather won't change in five
CACHE = {}               # lives as long as the server runs: (lat, lon) -> (saved_at, answer)


def fetch(url, timeout):
    """The real call, in the lab's shape: (status, headers, body_text). Course code: read it, keep it.

    urlopen answers 200 normally, but it RAISES for a 429 or a 500 (deck s2-w8-d3, note http-errors):
    urllib.error.HTTPError carries the status in e.code and the headers in e.headers, so we hand those back
    as an answer instead of a crash. A service that goes quiet raises TimeoutError, which get_weather catches.
    """
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, r.headers, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read().decode("utf-8", "replace")
    except urllib.error.URLError as e:        # no network, or the name didn't resolve
        if isinstance(e.reason, TimeoutError):
            raise e.reason
        raise TimeoutError("could not reach the weather service")


def weather_url(lat, lon):
    return BASE + "?" + urlencode({"latitude": lat, "longitude": lon, "current": "temperature_2m,precipitation"})


def get_weather(lat, lon, fetch, now, cache):
    """{"ok": True, "temp_c": 14.2, "rain_mm": 0.8}, or {"ok": False, "error": "..."} (plus "retry_after" for a 429).

    fetch(url, timeout=...) -> (status, headers, body_text). now() -> seconds. cache: the dict above.
    """
    # TODO 10 (deck s2-w8-d3 and your lab-s2v2-weather): paste your lab's get_weather body here. In order:
    #   1. a fresh answer for (round(lat, 2), round(lon, 2)) in cache, younger than CACHE_SECONDS? Return it.
    #   2. status, headers, body = fetch(weather_url(lat, lon), timeout=5); a TimeoutError means ok False, "try again".
    #   3. status 429: ok False with "retry_after" = int(headers.get("Retry-After", "60")). Don't call again.
    #   4. any other status that isn't 200: ok False, and say the status.
    #   5. json.loads(body)["current"]: temperature_2m and precipitation must be numbers, or ok False about the shape.
    #   6. save (now(), answer) in cache and return {"ok": True, "temp_c": ..., "rain_mm": ...}. Never cache a failure.
    key = (round(lat, 2), round(lon, 2))
    cached = cache.get(key)
    if cached is not None and now() - cached[0] < CACHE_SECONDS:
        return cached[1]

    try:
        status, headers, body = fetch(weather_url(lat, lon), timeout=5)
    except TimeoutError:
        return {"ok": False, "error": "try again"}
    if status == 429:
        return {"ok": False, "error": "weather service is busy", "retry_after": int(headers.get("Retry-After", "60"))}
    if status != 200:
        return {"ok": False, "error": f"weather service answered with status {status}"}

    try:
        current = json.loads(body)["current"]
        temperature = current["temperature_2m"]
        precipitation = current["precipitation"]
    except (KeyError, TypeError, ValueError):
        return {"ok": False, "error": "weather reply has an unexpected shape"}
    if (isinstance(temperature, bool) or not isinstance(temperature, (int, float))
            or isinstance(precipitation, bool) or not isinstance(precipitation, (int, float))):
        return {"ok": False, "error": "weather reply has an unexpected shape"}

    answer = {"ok": True, "temp_c": temperature, "rain_mm": precipitation}
    cache[key] = (now(), answer)
    return answer
