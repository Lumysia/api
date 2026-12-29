# AGENTS.md

A static API: a scheduled workflow turns `config.toml` into files that GitHub Pages serves. Python standard library only, so there are no dependencies to keep up.

## Layout

- `config.toml`: `base_url`, and one `[[endpoints.<name>]]` table per thing served.
- `build.py`: builds each entry's file and lists it in `index.json`. It knows nothing about any particular endpoint.
- `web.py`: HTTP with retries, shared by all endpoints.
- `endpoints/<name>`: one module or package per endpoint, found by its name in the config.
- `endpoints/podcast/<platform>.py`: one module per podcast platform, found by the entry's `platform`.
- `site/`: the output, not committed. An entry is served at `<base_url>/<endpoint>/<key>.<suffix>`.
- `.github/workflows/build.yml` builds and deploys every hour and on code or config changes. `keepalive.yml` makes an empty commit after 45 quiet days, because GitHub disables scheduled workflows after 60 days without repository activity.

## Adding a platform

Add `endpoints/podcast/<platform>.py` with `fetch(account)`. The docstring of `endpoints/podcast/__init__.py` describes it and `xiaoyuzhou.py` is an example. List it in the README table.

## Adding an endpoint

Add `endpoints/<name>.py` with:

- `SUFFIX`: the file extension.
- `key(entry) -> str`: the entry's path, unique within the endpoint and stable, because it is part of the public URL.
- `build(entry, url) -> (str, dict)`: the file's content, and extra fields for `index.json`. Raise when the source can't be read.

Describe it in the README.

## Rules

- Nothing is stored between runs: a file holds what its source shows now.
- Every deploy replaces the whole site, so an entry that fails to build reuses its published copy and is marked `"stale": true` in the index. Leaving it out would take a live URL down. The run fails, and nothing is deployed, only when every entry failed.
- A podcast episode's `guid` is the platform's episode id. Changing it makes podcast apps show every episode twice.

## Checking a change

There is no test suite. Build into a scratch directory, then parse the feed:

```sh
python3 build.py --config /tmp/test.toml --site /tmp/site
python3 -c "import sys, xml.dom.minidom as m; m.parse(sys.argv[1])" /tmp/site/podcast/<platform>/<id>.xml
```
