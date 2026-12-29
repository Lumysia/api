# xiaoyuzhou-feeds

Podcast RSS feeds for shows hosted on [Xiaoyuzhou](https://www.xiaoyuzhoufm.com), which does not publish feeds for the shows it hosts. A scheduled GitHub Actions run reads each show's public page every hour and GitHub Pages serves the result, so any podcast app can subscribe.

## Feeds

| Show | Feed |
|---|---|
| 水母多多 | https://lumysia.github.io/xiaoyuzhou-feeds/6b3317947fb1ebc5da9062cf.xml |

## Adding a show

Put the show's id (the 24-character part of `https://www.xiaoyuzhoufm.com/podcast/<id>`) on its own line in `podcasts.txt`. The push triggers a build; the feed appears at `https://lumysia.github.io/xiaoyuzhou-feeds/<id>.xml`.

## How it works

`build.py` (standard library only) reads the JSON that the show page embeds, fetches show notes from each new episode's page, and keeps every episode it has seen in `data/<id>.json`. The show page only lists recent episodes, so a feed holds everything published since the show was added here, plus whatever the page listed at that time. Paid or private episodes have no public audio and are skipped.

Run it locally with `python3 build.py`.
