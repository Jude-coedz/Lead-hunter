"""Simple file-based cache. Don't re-scrape the same company twice."""

import json
import hashlib
from pathlib import Path
from datetime import datetime, timedelta
from .config import CACHE_DIR


def _cache_key(url: str) -> str:
    """Create a filesystem-safe key from a URL."""
    return hashlib.md5(url.encode()).hexdigest()


def get_cached(url: str, max_age_hours: int = 24) -> dict | None:
    """Return cached data if it exists and isn't expired."""
    cache_file = CACHE_DIR / f"{_cache_key(url)}.json"

    if not cache_file.exists():
        return None

    try:
        data = json.loads(cache_file.read_text())
        cached_at = datetime.fromisoformat(data.get("cached_at", ""))
        if datetime.now() - cached_at > timedelta(hours=max_age_hours):
            return None  # expired
        return data.get("payload")
    except (json.JSONDecodeError, ValueError, KeyError):
        return None


def set_cached(url: str, payload: dict) -> None:
    """Write data to cache."""
    cache_file = CACHE_DIR / f"{_cache_key(url)}.json"
    cache_file.write_text(json.dumps({
        "url": url,
        "cached_at": datetime.now().isoformat(),
        "payload": payload,
    }, indent=2, default=str))


def clear_cache() -> int:
    """Delete all cache files. Returns count of files removed."""
    count = 0
    for f in CACHE_DIR.glob("*.json"):
        f.unlink()
        count += 1
    return count
