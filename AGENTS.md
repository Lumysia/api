# AGENTS.md

Builds podcast RSS feeds for Xiaoyuzhou-hosted shows; GitHub Pages serves `docs/`.

- `build.py`: the whole program, Python standard library only (no dependencies to keep up).
- `podcasts.txt`: one show id per line, `#` starts a comment. `base_url.txt`: the Pages URL used in each feed's self link.
- `data/<id>.json`: every episode seen so far. It is the only record of episodes that have dropped off the show page, so never delete or regenerate it from scratch.
- `docs/<id>.xml`: generated feeds. Episode `guid` is the Xiaoyuzhou episode id and must stay stable, or podcast apps show duplicates.
- `.github/workflows/feeds.yml`: hourly build that commits changes, plus an empty commit after 45 quiet days because GitHub disables scheduled workflows in repos with no activity for 60 days.

Check a change with `python3 build.py` and parse the output with `python3 -c "import xml.dom.minidom as m; m.parse('docs/<id>.xml')"`.
