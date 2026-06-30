import json
import os
import time

CACHE_PATH = os.path.join(os.path.dirname(__file__), "gemini_cache.json")
CACHE_TTL = 24 * 3600  # 24 h

def load_cache():
    if os.path.exists(CACHE_PATH):
        try:
            with open(CACHE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_cache(data):
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f)

def get_cached(url):
    cache = load_cache()
    entry = cache.get(url)
    if entry and time.time() - entry["ts"] < CACHE_TTL:
        return entry["result"]
    return None

def set_cached(url, result):
    cache = load_cache()
    cache[url] = {"ts": time.time(), "result": result}
    save_cache(cache)
