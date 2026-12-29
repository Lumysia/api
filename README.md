# api

A small API made of static files. GitHub Actions rebuilds it every hour and GitHub Pages serves it, so there is no server to run. It suits anything that can be worked out ahead of time and fetched with a plain GET.

[`index.json`](https://lumysia.github.io/api/index.json) lists every live URL.

## Endpoints

### `podcast`

RSS feeds for podcasts whose platform doesn't publish one. Subscribe to the URL in any podcast app.

```
https://lumysia.github.io/api/podcast/<platform>/<id>.xml
```

| Platform | `platform` | `id` |
|---|---|---|
| [Xiaoyuzhou](https://www.xiaoyuzhoufm.com) | `xiaoyuzhou` | the last part of `https://www.xiaoyuzhoufm.com/podcast/<id>` |

A feed holds the episodes the show's page currently lists, about the latest 15 on Xiaoyuzhou. Episodes without public audio, such as paid ones, are left out.

## Configuration

Everything served is an entry in `config.toml`:

```toml
[[endpoints.podcast]]
platform = "xiaoyuzhou"
id = "<id>"
name = "My name for it" # optional, replaces the show's own title
```

Pushing the change to `main` builds and publishes it.

To run your own copy, fork the repo, set `base_url` and your entries in `config.toml`, choose "GitHub Actions" as the source under Settings → Pages, and enable the workflows in the Actions tab.

## Development

Python 3.12 or newer, no dependencies. `python3 build.py` writes the site to `site/`. How the pieces fit together, and how to add a platform or an endpoint, is in [AGENTS.md](AGENTS.md).
