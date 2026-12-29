"""Podcast RSS feeds for shows whose platform publishes none.

A platform is a module in this package with one function:

    fetch(account) -> {"title": ..., "episodes": [{"id": ..., ...}, ...], ...}

`account` is the id from config.toml. The fields are the ones `render` reads.
"""

import importlib
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import format_datetime

SUFFIX = "xml"
ITUNES = "http://www.itunes.com/dtds/podcast-1.0.dtd"
ATOM = "http://www.w3.org/2005/Atom"
NOT_XML = re.compile(r"[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")

ET.register_namespace("itunes", ITUNES)
ET.register_namespace("atom", ATOM)


def key(entry: dict) -> str:
    return f"{entry['platform']}/{entry['id']}"


def build(entry: dict, url: str) -> tuple[str, dict]:
    platform = importlib.import_module(f"{__name__}.{entry['platform']}")
    show = platform.fetch(entry["id"])
    show["title"] = entry.get("name") or show["title"]
    details = {
        "platform": entry["platform"],
        "id": entry["id"],
        "name": show["title"],
        "source": show["link"],
        "episodes": len(show["episodes"]),
    }
    return render(show, url), details


def add(parent: ET.Element, tag: str, text: object = None, **attributes: object) -> ET.Element:
    clean = {name: NOT_XML.sub("", str(value)) for name, value in attributes.items()}
    element = ET.SubElement(parent, tag, clean)
    if text is not None:
        element.text = NOT_XML.sub("", str(text))
    return element


def rfc822(iso: str) -> str:
    return format_datetime(datetime.fromisoformat(iso).astimezone(timezone.utc), usegmt=True)


def render(show: dict, url: str) -> str:
    rss = ET.Element("rss", version="2.0")
    channel = add(rss, "channel")
    add(channel, "title", show["title"])
    add(channel, "link", show["link"])
    add(channel, f"{{{ATOM}}}link", href=url, rel="self", type="application/rss+xml")
    add(channel, "description", show["description"] or show["title"])
    add(channel, "language", show["language"])
    add(channel, f"{{{ITUNES}}}author", show["author"])
    add(channel, f"{{{ITUNES}}}explicit", "false")
    if show["image"]:
        add(channel, f"{{{ITUNES}}}image", href=show["image"])
        image = add(channel, "image")
        add(image, "url", show["image"])
        add(image, "title", show["title"])
        add(image, "link", show["link"])

    for episode in sorted(show["episodes"], key=lambda item: item["published"], reverse=True):
        item = add(channel, "item")
        add(item, "title", episode["title"])
        add(item, "link", episode["link"])
        add(item, "guid", episode["id"], isPermaLink="false")
        add(item, "pubDate", rfc822(episode["published"]))
        add(item, "enclosure", url=episode["audio"], length=episode["size"], type=episode["type"])
        add(item, f"{{{ITUNES}}}duration", episode["duration"])
        add(item, f"{{{ITUNES}}}summary", episode["summary"])
        if episode["image"]:
            add(item, f"{{{ITUNES}}}image", href=episode["image"])
        add(item, "description", episode["notes"])

    ET.indent(rss)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(rss, encoding="unicode") + "\n"
