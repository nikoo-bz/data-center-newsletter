---
name: newsletter
description: Generate the weekly data center newsletter from a list of RSS feeds. Fetches this week's articles, scrapes each with Firecrawl into markdown, summarizes them, and renders the existing HTML template. Trigger when the user says "generate the newsletter", "run the newsletter skill", "make this week's newsletter", or "build the data center weekly".
license: MIT
metadata:
  author: christhorne
  version: "0.1.0"
---

# newsletter

Builds a weekly HTML newsletter end-to-end:

1. RSS/Atom feeds → recent article URLs
2. Firecrawl → markdown for each article
3. Claude (you) → classify + summarize each piece into hed/dek/source
4. Render → finished HTML at the path set in the config

The mechanical steps are Python helpers. You do step 3 yourself, inline, using the voice guide below.

## Files in this skill

- `fetch_feeds.py` — reads `feeds.txt`, returns recent articles JSON
- `scrape.py` — calls Firecrawl `/v1/scrape` (cached under `.cache/`)
- `render.py` — applies the template
- `template.html` — the HTML scaffold with `{{PLACEHOLDER}}` tokens
- `config.example.json` / `feeds.example.txt` — copy these to `config.json` / `feeds.txt`
- `references/palettes.md` — the 8 section color palettes
- `references/template-anatomy.md` — what each placeholder controls

## How to run

Use this exact sequence. Do not improvise unless the user asks for a change.

### 1. Locate config

Default: `~/.claude/skills/newsletter/config.json`. If the user provides a different path, use that. If the default doesn't exist, copy `config.example.json` → `config.json` and the user's `feeds.txt` location to it before running.

### 2. Check environment

Run `printenv FIRECRAWL_API_KEY | head -c 8`. If empty, stop and tell the user:

> Set `FIRECRAWL_API_KEY` in your shell first. Example:
> `echo 'export FIRECRAWL_API_KEY=fc-xxxxxxxx' >> ~/.zshrc && source ~/.zshrc`

### 3. Fetch feeds

```
python3 ~/.claude/skills/newsletter/fetch_feeds.py \
  --config <config-path> \
  --output /tmp/newsletter_raw.json
```

Stderr will show one line per feed. If every feed fails, stop and surface the error — don't continue with an empty list.

### 4. Scrape articles

```
python3 ~/.claude/skills/newsletter/scrape.py \
  --input /tmp/newsletter_raw.json \
  --output /tmp/newsletter_scraped.json
```

Cached articles print `[CACHED]` and cost nothing. New ones print `[OK]`. Individual failures (`[FAIL]`) don't abort the run.

### 5. Summarize and classify (you do this)

Read `/tmp/newsletter_scraped.json`. It's a list of `{"markdown": "...", "metadata": {...}}` envelopes. For each article:

1. Skim the markdown (the first ~1000 chars is usually enough).
2. **Classify** it into one of the `id` values from `config.sections`. If nothing fits well, drop it. Don't force a fit.
3. Write a **hed** (one short headline, ~6–14 words, sentence case, no trailing period unless it's a quote).
4. Write a **dek** (1–3 sentences, ~30–60 words). Tight, past-tense fact + forward implication. Use the voice guide below.
5. Write a **src** (the publication name — derive from `metadata.feed_title`, `metadata.ogSiteName`, or the URL host).

Pick at most **one lead story per section** — the highest-impact piece. The rest are regular stories. Cap each section at `config.max_stories_per_section`.

For a `numbers` section (kind: "numbers"), produce 4–8 metric cards: `{"big": "$21bn", "aria": "21 billion dollars", "label": "what it measures"}`. Pull figures from the scraped markdown.

For a `deep` section, surface 2–3 longer/analytical pieces. Same shape as stories.

If the config has `"lede": "auto"`, write a 2–3 sentence editor's note summarizing the week's themes for `lede`.

Write the result to `/tmp/newsletter_stories.json` in this shape:

```json
{
  "lede": "Capital is flowing at a scale that…",
  "sections": [
    {
      "id": "infra",
      "lead": {"hed": "…", "url": "…", "dek": "…", "src": "Data Center Dynamics"},
      "stories": [
        {"hed": "…", "url": "…", "dek": "…", "src": "Bisnow"}
      ]
    },
    {
      "id": "numbers",
      "cards": [
        {"big": "$21bn", "aria": "21 billion dollars", "label": "Maharashtra–AirTrunk LoI"}
      ]
    }
  ]
}
```

Section ids that have nothing get omitted from `sections` (or left with empty `stories`).

### 6. Render

```
python3 ~/.claude/skills/newsletter/render.py \
  --config <config-path> \
  --stories /tmp/newsletter_stories.json
```

This writes to `config.output_path` (default `~/Downloads/data_center_weekly_latest.html`) and prints a one-line summary.

### 7. Report

Tell the user:
- Output path
- Per-section story counts (from render.py stdout)
- Any feeds that failed
- Any articles that failed to scrape

## Voice guide

Read 2–3 dek samples from the v3 template before writing your first one. Quick reference:

**Hed examples**
- "DigitalBridge hires Newmark exec and battery unicorn founder"
- "Texas ERCOT rules could put billions of data center projects at risk"
- "Compass walks away from Prince William: 'We'll go to another spot'"

**Dek examples**
- "Fresh off its $4bn SoftBank acquisition, DigitalBridge added Brent Mayo from Newmark as MD for data center investment management and Zenobē Energy founder Nicholas Beatty as operating partner for energy transition. The double hire signals the firm's next push is power-aware capital deployment."
- "ERCOT's board approved two rule packages that would impose nonrefundable fees, site-control proofs, and grid 'ride-through' requirements on large loads. Industry says redesigning to comply would cost billions and take years. PUC review pending."

Rules:
- Past tense for events.
- One concrete number or proper noun per dek if available.
- Em dashes ( — ) are fine. Avoid hype words ("revolutionary", "groundbreaking").
- The forward-implication clause is what makes it a newsletter, not a recap.
- Sources go in `src`, never repeated in the dek.

## Palettes

See `references/palettes.md`. Each `config.sections[].palette` must be one of: `infra`, `deals`, `power`, `chips`, `policy`, `people`, `numbers`, `deep`.

## When something goes wrong

- **Feed parse fails**: skip that feed, keep going. Tell the user at the end.
- **Firecrawl 401**: API key is wrong — stop and tell the user.
- **Firecrawl 429**: scrape.py retries with backoff. If it still fails on many articles, ask the user to wait and rerun (cache will save the successful ones).
- **No articles in window**: tell the user — maybe widen `days_window` in the config.
- **Render fails**: usually a missing placeholder. Check that `template.html` has all the tokens.
