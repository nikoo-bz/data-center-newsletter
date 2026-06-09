# data-center-newsletter

A weekly newsletter on the data center industry — and the Claude Code skill that builds it.

The repo holds three things:

1. **`.claude/skills/newsletter/`** — a Claude Code skill that fetches RSS feeds, scrapes articles via [Firecrawl](https://firecrawl.dev), and renders a styled HTML newsletter.
2. **`issues/`** — the archive of generated weekly issues.
3. **Hand-curated reference issues at the repo root** — the original designs the skill's template is based on.

## How the skill works

```
RSS feeds  ─▶  fetch_feeds.py  ─▶  this week's URLs
                                        │
                                        ▼
                                  scrape.py  ─▶  Firecrawl ─▶  markdown per article
                                        │
                                        ▼
                              Claude (you) classifies + summarizes
                                        │
                                        ▼
                                  render.py  ─▶  styled HTML
```

The mechanical steps (fetch, scrape, render) are stdlib-only Python helpers. The classification and summarization step is done by Claude itself, inline, using the voice guide bundled with the skill.

## Install

```bash
# 1. Clone this repo, then copy the skill into your user Claude Code skills dir:
mkdir -p ~/.claude/skills
cp -r .claude/skills/newsletter ~/.claude/skills/

# 2. Set your Firecrawl API key (https://firecrawl.dev/app/api-keys)
echo 'export FIRECRAWL_API_KEY=fc-YOUR_KEY' >> ~/.zshrc
source ~/.zshrc

# 3. Optionally customize your feed list and config
cp ~/.claude/skills/newsletter/config.example.json ~/.claude/skills/newsletter/config.json
# edit ~/.claude/skills/newsletter/feeds.txt with your RSS URLs
```

## Use

In any Claude Code session, say:

> generate this week's newsletter

Claude will load the `newsletter` skill, run the fetcher and scraper, classify and summarize each article, and write the rendered HTML to `~/Downloads/data_center_weekly_latest.html` (or whatever path you set in `config.json`).

## Skill layout

| File | Purpose |
| --- | --- |
| `SKILL.md` | Instructions Claude follows to orchestrate a run |
| `fetch_feeds.py` | RSS/Atom → JSON of recent article URLs (stdlib only) |
| `scrape.py` | Firecrawl `/v1/scrape` calls, cached under `.cache/` |
| `render.py` | Template + stories JSON → final HTML |
| `template.html` | The styled scaffold with `{{TOKEN}}` placeholders |
| `config.example.json` | Default sections, palette, output path |
| `feeds.example.txt` | Annotated example feed list |
| `feeds.txt` | The curated feeds used to build the published issues |
| `references/palettes.md` | The 8 section color palettes baked into the template CSS |
| `references/template-anatomy.md` | What each placeholder controls and what NOT to do |

## Configuration

`config.json` defines:

- `title`, `issue_number`, `date` (or `"auto"` for today), `lede` (or `"auto"`)
- `sources_label` / `sources_footer` — strings shown in the meta-bar and footer
- `feeds_file` — path to your RSS list
- `days_window` — how far back to pull articles (default 7)
- `output_path` — where the rendered HTML lands
- `max_stories_per_section` — cap per section
- `sections` — each entry: `{id, label, palette, kind}`
  - `palette` ∈ `infra | deals | power | chips | policy | people | numbers | deep`
  - `kind` ∈ `"stories"` (lead + N story cards) or `"numbers"` (metric cards)

Sections with zero classified stories are dropped from both the body and the table of contents.

## Requirements

- Python 3.9+ (stdlib only — no `pip install` needed)
- A Firecrawl API key
- Claude Code installed and authenticated

## Why these feeds?

The curated `feeds.txt` shipped here covers the publications whose RSS endpoints return clean XML without User-Agent gating (verified June 2026):

- Data Center Knowledge
- Tom's Hardware
- The Register
- Light Reading
- Bisnow

Several other publications (Data Center Dynamics, Data Centre Magazine, Data Center Frontier, The Next Platform, SemiAnalysis, SDxCentral) currently 403 against automated fetches. If they unblock or move to a working endpoint, drop them into `feeds.txt`.

## License

MIT.
