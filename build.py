#!/usr/bin/env python3
"""Build podcast RSS feeds for shows hosted on Xiaoyuzhou (xiaoyuzhoufm.com).

Xiaoyuzhou does not publish RSS for shows it hosts itself. Its public show page
embeds the show and its recent episodes as JSON (Next.js `__NEXT_DATA__`), so
this script reads that, keeps every episode it has ever seen in
`data/<id>.json` (the page lists only the most recent ones), and writes
`docs/<id>.xml`, which GitHub Pages serves.

Standard library only. Usage: python3 build.py [podcasts.txt]
"""

from __future__ import annotations

import html
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DOCS = ROOT / "docs"
SITE = "https://www.xiaoyuzhoufm.com"
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', re.S)
ID = re.compile(r"[0-9a-f]{24}")


def fetch_page_data(path: str) -> dict:
    """Return the pageProps of a Xiaoyuzhou page, retrying transient failures."""
    for attempt in range(3):
        try:
            req = urllib.request.Request(SITE + path, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as resp:
                page = resp.read().decode("utf-8")
            match = NEXT_DATA.search(page)
            if not match:
                raise ValueError(f"no __NEXT_DATA__ in {path}")
            return json.loads(match.group(1))["props"]["pageProps"]
        except (urllib.error.URLError, TimeoutError, ValueError):
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))
    raise AssertionError("unreachable")


def episode_notes(eid: str) -> str:
    """Show notes as HTML. The episode page has the rich version; the show page only plain text."""
    episode = fetch_page_data(f"/episode/{eid}").get("episode") or {}
    return episode.get("shownotes") or ""


def plain_to_html(text: str) -> str:
    return "<p>" + html.escape(text).replace("\n", "<br>") + "</p>" if text else ""


def picture(image: dict | None) -> str:
    image = image or {}
    return image.get("picUrl") or image.get("largePicUrl") or ""


def update_store(pid: str) -> dict:
    """Merge the show page into data/<pid>.json and return the stored show."""
    store_path = DATA / f"{pid}.json"
    store = json.loads(store_path.read_text()) if store_path.exists() else {"episodes": {}}
    show = fetch_page_data(f"/podcast/{pid}")["podcast"]

    store["show"] = {
        "title": show.get("title", ""),
        "author": show.get("author", ""),
        "description": show.get("description") or show.get("brief") or "",
        "image": picture(show.get("image")),
    }
    for ep in show.get("episodes") or []:
        enclosure = (ep.get("enclosure") or {}).get("url")
        if not enclosure:
            continue  # paid or private episode without a public audio file
        old = store["episodes"].get(ep["eid"], {})
        media = ep.get("media") or {}
        notes = old.get("notes")
        if notes is None:
            try:
                notes = episode_notes(ep["eid"]) or plain_to_html(ep.get("description", ""))
            except Exception as err:  # keep the episode; try the notes again next run
                print(f"  notes for {ep['eid']} failed: {err}", file=sys.stderr)
                notes = None
        store["episodes"][ep["eid"]] = {
            "title": ep.get("title", ""),
            "pubDate": ep.get("pubDate", ""),
            "duration": ep.get("duration") or 0,
            "url": enclosure,
            "size": media.get("size") or 0,
            "type": media.get("mimeType") or "audio/mpeg",
            "image": picture(ep.get("image")),
            "notes": notes,
            "summary": ep.get("description", ""),
        }

    store_path.write_text(json.dumps(store, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    return store


def rfc822(iso: str) -> str:
    when = datetime.fromisoformat(iso.replace("Z", "+00:00")) if iso else datetime.now(timezone.utc)
    return format_datetime(when.astimezone(timezone.utc), usegmt=True)


def cdata(text: str) -> str:
    return "<![CDATA[" + text.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def render(pid: str, store: dict, feed_url: str) -> str:
    show = store["show"]
    episodes = sorted(store["episodes"].items(), key=lambda kv: kv[1]["pubDate"], reverse=True)
    items = []
    for eid, ep in episodes:
        items.append(
            f"""    <item>
      <title>{escape(ep["title"])}</title>
      <link>{SITE}/episode/{eid}</link>
      <guid isPermaLink="false">{eid}</guid>
      <pubDate>{rfc822(ep["pubDate"])}</pubDate>
      <enclosure url="{escape(ep["url"])}" length="{ep["size"]}" type="{escape(ep["type"])}"/>
      <itunes:duration>{ep["duration"]}</itunes:duration>
      <itunes:summary>{escape(ep["summary"])}</itunes:summary>"""
            + (f'\n      <itunes:image href="{escape(ep["image"])}"/>' if ep["image"] else "")
            + f"""
      <description>{cdata(ep["notes"] or plain_to_html(ep["summary"]))}</description>
    </item>"""
        )
    image = escape(show["image"])
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{escape(show["title"])}</title>
    <link>{SITE}/podcast/{pid}</link>
    <atom:link href="{escape(feed_url)}" rel="self" type="application/rss+xml"/>
    <description>{escape(show["description"] or show["title"])}</description>
    <language>zh-cn</language>
    <itunes:author>{escape(show["author"])}</itunes:author>
    <itunes:explicit>false</itunes:explicit>
    <itunes:image href="{image}"/>
    <image><url>{image}</url><title>{escape(show["title"])}</title><link>{SITE}/podcast/{pid}</link></image>
{chr(10).join(items)}
  </channel>
</rss>
"""


def main() -> int:
    list_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "podcasts.txt"
    pids = [ID.search(line).group(0) for line in list_path.read_text().splitlines()
            if ID.search(line.split("#", 1)[0])]
    base = (ROOT / "base_url.txt").read_text().strip().rstrip("/")
    DATA.mkdir(exist_ok=True)
    DOCS.mkdir(exist_ok=True)
    failed = 0
    for pid in pids:
        try:
            store = update_store(pid)
            (DOCS / f"{pid}.xml").write_text(render(pid, store, f"{base}/{pid}.xml"))
            print(f"{pid}: {store['show']['title']} ({len(store['episodes'])} episodes)")
        except Exception as err:
            failed += 1
            print(f"{pid}: failed: {err}", file=sys.stderr)
    (DOCS / ".nojekyll").touch()
    return 1 if failed == len(pids) and pids else 0


if __name__ == "__main__":
    sys.exit(main())
