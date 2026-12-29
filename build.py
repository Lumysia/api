#!/usr/bin/env python3
"""Build every endpoint entry in config.toml into a static site.

Usage: python3 build.py [--config FILE] [--site DIR]
"""

import argparse
import importlib
import json
import re
import shutil
import sys
import tomllib
from datetime import datetime, timezone
from pathlib import Path

import web

ROOT = Path(__file__).resolve().parent
KEY = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9._-]*(/[A-Za-z0-9_-][A-Za-z0-9._-]*)*")


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def published(base_url: str, path: str) -> tuple[str, dict]:
    """The live copy of a file and its index record, from the last deploy."""
    url = f"{base_url}/{path}"
    index = json.loads(web.get_text(f"{base_url}/index.json"))
    record = next(item for item in index["endpoints"] if item["url"] == url)
    return web.get_text(url), record


def build_entry(name: str, entry: dict, base_url: str, site: Path) -> tuple[dict, Exception | None]:
    """Write one entry's file. Returns its index record and the build error, if any."""
    endpoint = importlib.import_module(f"endpoints.{name}")
    key = endpoint.key(entry)
    if not KEY.fullmatch(key):
        raise ValueError(f"{key!r} cannot be used as a URL path")
    path = f"{name}/{key}.{endpoint.SUFFIX}"
    url = f"{base_url}/{path}"

    failure = None
    try:
        body, details = endpoint.build(entry, url)
    except Exception as error:
        failure = error
        try:
            body, details = published(base_url, path)
        except Exception:
            raise error
    write(site / path, body)
    return {**details, "endpoint": name, "url": url, "stale": failure is not None}, failure


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the static API.")
    parser.add_argument("--config", type=Path, default=ROOT / "config.toml")
    parser.add_argument("--site", type=Path, default=ROOT / "site")
    args = parser.parse_args()

    config = tomllib.loads(args.config.read_text(encoding="utf-8"))
    base_url = config["base_url"].rstrip("/")
    entries = [(name, entry) for name, items in config["endpoints"].items() for entry in items]
    if args.site.exists():
        shutil.rmtree(args.site)

    records = []
    failed = 0
    for name, entry in entries:
        try:
            record, failure = build_entry(name, entry, base_url, args.site)
            records.append(record)
        except Exception as error:
            failure = error
        if failure:
            failed += 1
            message = f"{entry}: {type(failure).__name__}: {failure}".replace("\n", " ")
            print(f"::error title={name}::{message}", flush=True)
        else:
            print(record["url"], flush=True)

    index = {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "endpoints": records,
    }
    write(args.site / "index.json", json.dumps(index, ensure_ascii=False, indent=2) + "\n")
    return 1 if entries and failed == len(entries) else 0


if __name__ == "__main__":
    sys.exit(main())
