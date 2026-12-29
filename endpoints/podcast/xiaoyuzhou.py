"""Xiaoyuzhou (xiaoyuzhoufm.com), read from the JSON its public pages embed."""

import html
import json
import re
from concurrent.futures import ThreadPoolExecutor

import web

SITE = "https://www.xiaoyuzhoufm.com"
PAGE_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)


def page_props(url: str) -> dict:
    match = PAGE_DATA.search(web.get_text(url))
    if not match:
        raise ValueError(f"no embedded data in {url}")
    return json.loads(match.group(1))["props"]["pageProps"]


def picture(image: dict | None) -> str:
    return (image or {}).get("picUrl") or ""


def as_html(text: str) -> str:
    return "<p>" + html.escape(text).replace("\n", "<br>") + "</p>" if text else ""


def notes(link: str, summary: str) -> str:
    """Show notes as HTML. The show page has only plain text, without the links."""
    try:
        return page_props(link)["episode"].get("shownotes") or as_html(summary)
    except Exception as error:
        print(f"::warning title=xiaoyuzhou show notes::{link}: {error}", flush=True)
        return as_html(summary)


def read_episode(episode: dict) -> dict:
    link = f"{SITE}/episode/{episode['eid']}"
    media = episode.get("media") or {}
    summary = episode.get("description") or ""
    return {
        "id": episode["eid"],
        "title": episode["title"],
        "link": link,
        "published": episode["pubDate"],
        "duration": episode.get("duration") or 0,
        "audio": episode["enclosure"]["url"],
        "size": media.get("size") or 0,
        "type": media.get("mimeType") or "audio/mpeg",
        "image": picture(episode.get("image")),
        "summary": summary,
        "notes": notes(link, summary),
    }


def fetch(account: str) -> dict:
    link = f"{SITE}/podcast/{account}"
    podcast = page_props(link)["podcast"]
    public = [item for item in podcast["episodes"] if (item.get("enclosure") or {}).get("url")]
    with ThreadPoolExecutor(max_workers=3) as pool:
        episodes = list(pool.map(read_episode, public))
    return {
        "title": podcast["title"],
        "link": link,
        "author": podcast.get("author") or "",
        "description": podcast.get("description") or podcast.get("brief") or "",
        "image": picture(podcast.get("image")),
        "language": "zh-cn",
        "episodes": episodes,
    }
