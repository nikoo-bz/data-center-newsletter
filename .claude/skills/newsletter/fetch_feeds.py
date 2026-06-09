#!/usr/bin/env python3
"""Fetch RSS/Atom feeds and emit a JSON list of recent articles.

Reads URLs from the feeds file referenced by --config. Filters by pub date
within the config's `days_window`. Uses stdlib only.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from xml.etree import ElementTree as ET

USER_AGENT = "newsletter-skill/0.1 (+https://github.com/) Python-urllib"
TIMEOUT = 10

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "dc": "http://purl.org/dc/elements/1.1/",
    "content": "http://purl.org/rss/1.0/modules/content/",
}


def log(msg: str) -> None:
    print(msg, file=sys.stderr)


def expand(p: str) -> str:
    return os.path.expanduser(os.path.expandvars(p))


def read_feeds_file(path: str) -> list:
    urls = []
    with open(expand(path)) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            urls.append(line)
    return urls


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return resp.read()


def parse_date(raw: str):
    if not raw:
        return None
    raw = raw.strip()
    try:
        dt = parsedate_to_datetime(raw)
        if dt is not None:
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        pass
    iso = raw.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(iso)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        pass
    return None


def localname(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def get_child_text(elem, *names):
    for name in names:
        for child in elem:
            if localname(child.tag) == name:
                if child.text:
                    return child.text.strip()
                href = child.attrib.get("href")
                if href:
                    return href.strip()
    return ""


def parse_feed(feed_url: str, body: bytes) -> tuple:
    """Return (feed_title, [items])."""
    root = ET.fromstring(body)
    root_local = localname(root.tag)

    items = []
    feed_title = ""

    if root_local == "rss":
        channel = next((c for c in root if localname(c.tag) == "channel"), None)
        if channel is None:
            return ("", [])
        feed_title = get_child_text(channel, "title")
        for item in channel:
            if localname(item.tag) != "item":
                continue
            title = get_child_text(item, "title")
            link = get_child_text(item, "link")
            pub = get_child_text(item, "pubDate", "date")
            if not link:
                continue
            items.append({"title": title, "url": link, "pub_raw": pub})
        return (feed_title, items)

    if root_local == "feed":
        feed_title = get_child_text(root, "title")
        for entry in root:
            if localname(entry.tag) != "entry":
                continue
            title = get_child_text(entry, "title")
            link = ""
            for child in entry:
                if localname(child.tag) == "link":
                    href = child.attrib.get("href")
                    rel = child.attrib.get("rel", "alternate")
                    if href and rel == "alternate":
                        link = href.strip()
                        break
                    if href and not link:
                        link = href.strip()
            pub = get_child_text(entry, "published", "updated")
            if not link:
                continue
            items.append({"title": title, "url": link, "pub_raw": pub})
        return (feed_title, items)

    return ("", [])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    config = json.loads(Path(expand(args.config)).read_text())
    feeds_file = expand(config["feeds_file"])
    days_window = int(config.get("days_window", 7))

    cutoff = datetime.now(timezone.utc) - timedelta(days=days_window)
    feed_urls = read_feeds_file(feeds_file)
    log(f"Reading {len(feed_urls)} feed(s); cutoff = {cutoff.isoformat()}")

    seen_urls = set()
    out = []

    for feed_url in feed_urls:
        try:
            body = fetch(feed_url)
        except (urllib.error.URLError, TimeoutError) as e:
            log(f"[FAIL fetch] {feed_url} -> {e}")
            continue

        try:
            feed_title, items = parse_feed(feed_url, body)
        except ET.ParseError as e:
            log(f"[FAIL parse] {feed_url} -> {e}")
            continue

        kept = 0
        for item in items:
            url = item["url"]
            if url in seen_urls:
                continue
            pub_dt = parse_date(item.get("pub_raw", ""))
            if pub_dt is None or pub_dt < cutoff:
                continue
            seen_urls.add(url)
            out.append({
                "url": url,
                "title": item.get("title", ""),
                "pub_date": pub_dt.isoformat(),
                "feed_url": feed_url,
                "feed_title": feed_title,
            })
            kept += 1
        log(f"[OK] {feed_url} -> {kept}/{len(items)} within window")

    out.sort(key=lambda x: x["pub_date"], reverse=True)
    Path(expand(args.output)).write_text(json.dumps(out, indent=2))
    log(f"Wrote {len(out)} article(s) to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
