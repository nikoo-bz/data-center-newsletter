#!/usr/bin/env python3
"""Scrape each article URL via Firecrawl and emit a JSON list matching the
shape of articles.json: [{"markdown": "...", "metadata": {...}}, ...].

Caches per-URL results under ~/.claude/skills/newsletter/.cache/. Stdlib only.
"""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

FIRECRAWL_URL = "https://api.firecrawl.dev/v1/scrape"
CACHE_DIR = Path(os.path.expanduser("~/.claude/skills/newsletter/.cache"))
TIMEOUT = 30
MAX_RETRIES = 3


def log(msg: str) -> None:
    print(msg, file=sys.stderr)


def expand(p: str) -> str:
    return os.path.expanduser(os.path.expandvars(p))


def cache_path(url: str) -> Path:
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()
    return CACHE_DIR / f"{digest}.json"


def cache_fresh(path: Path, ttl_days: int) -> bool:
    if not path.exists():
        return False
    age_seconds = time.time() - path.stat().st_mtime
    return age_seconds < ttl_days * 86400


def firecrawl_scrape(api_key: str, url: str) -> dict:
    payload = json.dumps({
        "url": url,
        "formats": ["markdown"],
        "onlyMainContent": True,
    }).encode("utf-8")
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    req = urllib.request.Request(FIRECRAWL_URL, data=payload, headers=headers, method="POST")

    last_err = None
    for attempt in range(MAX_RETRIES):
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code in (429, 500, 502, 503, 504) and attempt < MAX_RETRIES - 1:
                wait = 2 ** attempt
                log(f"  retry in {wait}s (HTTP {e.code})")
                time.sleep(wait)
                continue
            raise
        except (urllib.error.URLError, TimeoutError) as e:
            last_err = e
            if attempt < MAX_RETRIES - 1:
                wait = 2 ** attempt
                log(f"  retry in {wait}s ({e})")
                time.sleep(wait)
                continue
            raise
    if last_err:
        raise last_err


def normalize(fc_response: dict, fallback_url: str) -> dict:
    """Reshape Firecrawl response into the {markdown, metadata} envelope."""
    data = fc_response.get("data", fc_response)
    markdown = data.get("markdown", "") or ""
    metadata = data.get("metadata", {}) or {}
    metadata.setdefault("sourceURL", fallback_url)
    metadata.setdefault("url", fallback_url)
    return {"markdown": markdown, "metadata": metadata}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="articles_raw.json from fetch_feeds.py")
    ap.add_argument("--output", required=True)
    ap.add_argument("--ttl-days", type=int, default=14)
    args = ap.parse_args()

    api_key = os.environ.get("FIRECRAWL_API_KEY")
    if not api_key:
        log("ERROR: FIRECRAWL_API_KEY env var is not set")
        return 2

    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    items = json.loads(Path(expand(args.input)).read_text())
    log(f"Scraping {len(items)} article(s)")

    out = []
    for i, item in enumerate(items, 1):
        url = item["url"]
        cp = cache_path(url)
        prefix = f"[{i}/{len(items)}]"

        if cache_fresh(cp, args.ttl_days):
            try:
                cached = json.loads(cp.read_text())
                out.append(cached)
                log(f"{prefix} [CACHED] {url}")
                continue
            except (json.JSONDecodeError, OSError):
                pass

        try:
            fc = firecrawl_scrape(api_key, url)
            envelope = normalize(fc, url)
            envelope["metadata"].setdefault("title", item.get("title", ""))
            envelope["metadata"].setdefault("feed_url", item.get("feed_url", ""))
            envelope["metadata"].setdefault("feed_title", item.get("feed_title", ""))
            envelope["metadata"].setdefault("pub_date", item.get("pub_date", ""))
            envelope["metadata"]["scrapedAt"] = datetime.now(timezone.utc).isoformat()
            cp.write_text(json.dumps(envelope, indent=2))
            out.append(envelope)
            log(f"{prefix} [OK] {url}")
        except Exception as e:
            log(f"{prefix} [FAIL] {url} -> {e}")
            continue

    Path(expand(args.output)).write_text(json.dumps(out, indent=2))
    log(f"Wrote {len(out)} article(s) to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
