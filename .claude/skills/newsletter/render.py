#!/usr/bin/env python3
"""Render the newsletter HTML by substituting placeholder tokens in template.html.

Reads:
  --config   path to config.json (defines sections, title, issue number, etc.)
  --stories  path to stories.json (Claude-curated content)

Writes the HTML to config["output_path"] (or --output if provided).
"""
import argparse
import html
import json
import os
import sys
from datetime import datetime
from pathlib import Path

WORDS_PER_MIN = 200
HERE = Path(__file__).resolve().parent


def expand(p: str) -> str:
    return os.path.expanduser(os.path.expandvars(p))


def esc(text: str) -> str:
    return html.escape(text or "", quote=True)


def esc_attr(text: str) -> str:
    return html.escape(text or "", quote=True)


def fmt_date(value: str) -> str:
    if not value or value == "auto":
        return datetime.now().strftime("%B %-d, %Y")
    return value


def section_kind(cfg_section: dict) -> str:
    return cfg_section.get("kind", "stories")


def render_story_card(story: dict, palette: str) -> str:
    hed = esc(story.get("hed", ""))
    url = esc_attr(story.get("url", ""))
    dek = esc(story.get("dek", ""))
    src = esc(story.get("src", ""))
    hed_html = f'<a href="{url}" target="_blank" rel="noopener">{hed}</a>' if url else hed
    return (
        '  <article class="story">\n'
        f'    <div class="story-bar bar-{palette}"></div>\n'
        '    <div>\n'
        f'      <div class="story-hed">{hed_html}</div>\n'
        f'      <div class="story-dek">{dek}</div>\n'
        f'      <div class="story-src">{src}</div>\n'
        '    </div>\n'
        '  </article>'
    )


def render_lead_card(lead: dict) -> str:
    hed = esc(lead.get("hed", ""))
    url = esc_attr(lead.get("url", ""))
    dek = esc(lead.get("dek", ""))
    src = esc(lead.get("src", ""))
    hed_html = f'<a href="{url}" target="_blank" rel="noopener">{hed}</a>' if url else hed
    return (
        '  <article class="lead-story" aria-label="Lead story">\n'
        '    <div class="lead-badge">Lead story</div>\n'
        f'    <div class="lead-hed">{hed_html}</div>\n'
        f'    <div class="lead-dek">{dek}</div>\n'
        f'    <div class="lead-src">{src}</div>\n'
        '  </article>'
    )


def render_number_card(card: dict) -> str:
    big = esc(card.get("big", ""))
    label = esc(card.get("label", ""))
    aria = esc_attr(card.get("aria", card.get("big", "")))
    return (
        '    <div class="num-card" role="listitem">'
        f'<div class="num-big" aria-label="{aria}">{big}</div>'
        f'<div class="num-label">{label}</div></div>'
    )


def render_stories_section(cfg: dict, content: dict) -> str:
    sid = cfg["id"]
    label = esc(cfg["label"])
    palette = cfg["palette"]
    lead = content.get("lead")
    stories = content.get("stories", [])
    count = len(stories) + (1 if lead else 0)
    body = []
    body.append(f'<section class="section" id="{sid}" aria-labelledby="{sid}-heading">')
    body.append('  <div class="section-header">')
    body.append(f'    <span class="section-tag tag-{palette}" id="{sid}-heading">{label}</span>')
    body.append(f'    <span class="story-count">{count} stor{"y" if count == 1 else "ies"}</span>')
    body.append('  </div>')
    if lead:
        body.append(render_lead_card(lead))
    for s in stories:
        body.append(render_story_card(s, palette))
    body.append('</section>')
    return "\n".join(body)


def render_numbers_section(cfg: dict, content: dict) -> str:
    sid = cfg["id"]
    label = esc(cfg["label"])
    palette = cfg["palette"]
    cards = content.get("cards", [])
    body = []
    body.append(f'<section class="section" id="{sid}" aria-labelledby="{sid}-heading">')
    body.append('  <div class="section-header">')
    body.append(f'    <span class="section-tag tag-{palette}" id="{sid}-heading">{label}</span>')
    body.append('  </div>')
    body.append('  <div class="numbers-row" role="list">')
    for c in cards:
        body.append(render_number_card(c))
    body.append('  </div>')
    body.append('</section>')
    return "\n".join(body)


def build_toc(non_empty_sections: list) -> str:
    lines = []
    for cfg in non_empty_sections:
        lines.append(f'      <a class="toc-item" href="#{cfg["id"]}">{esc(cfg["label"])}</a>')
    return "\n".join(lines)


def estimate_read_minutes(stories_data: dict, lede_text: str) -> int:
    words = len(lede_text.split())
    for sect in stories_data.get("sections", []):
        obj = sect.get("lead")
        if obj:
            words += len((obj.get("hed", "") + " " + obj.get("dek", "")).split())
        for s in sect.get("stories", []):
            words += len((s.get("hed", "") + " " + s.get("dek", "")).split())
        for c in sect.get("cards", []):
            words += len((c.get("big", "") + " " + c.get("label", "")).split())
    return max(1, round(words / WORDS_PER_MIN))


def count_stories(non_empty_sections: list, stories_by_id: dict, exclude_ids=("deep",)) -> int:
    total = 0
    for cfg in non_empty_sections:
        if cfg["id"] in exclude_ids or section_kind(cfg) == "numbers":
            continue
        content = stories_by_id.get(cfg["id"], {})
        if content.get("lead"):
            total += 1
        total += len(content.get("stories", []))
    return total


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--stories", required=True)
    ap.add_argument("--output", default=None, help="Override config.output_path")
    ap.add_argument("--template", default=str(HERE / "template.html"))
    args = ap.parse_args()

    config = json.loads(Path(expand(args.config)).read_text())
    stories_data = json.loads(Path(expand(args.stories)).read_text())
    template = Path(expand(args.template)).read_text()

    stories_by_id = {s["id"]: s for s in stories_data.get("sections", [])}

    non_empty = []
    for cfg in config["sections"]:
        content = stories_by_id.get(cfg["id"], {})
        if section_kind(cfg) == "numbers":
            if content.get("cards"):
                non_empty.append(cfg)
        else:
            if content.get("lead") or content.get("stories"):
                non_empty.append(cfg)

    sections_html_parts = []
    for cfg in non_empty:
        content = stories_by_id.get(cfg["id"], {})
        if section_kind(cfg) == "numbers":
            sections_html_parts.append(render_numbers_section(cfg, content))
        else:
            sections_html_parts.append(render_stories_section(cfg, content))
    sections_html = "\n\n".join(sections_html_parts)

    toc_html = build_toc(non_empty)
    lede_text = stories_data.get("lede") or config.get("lede") or ""
    if lede_text == "auto":
        lede_text = ""
    read_minutes = estimate_read_minutes(stories_data, lede_text)
    story_count = count_stories(non_empty, stories_by_id)

    issue_date = fmt_date(config.get("date", "auto"))
    sources_meta = config.get("sources_label", "")
    sources_footer = config.get("sources_footer", sources_meta)

    replacements = {
        "{{TITLE}}": esc(config.get("title", "Weekly")),
        "{{ISSUE_NUMBER}}": esc(str(config.get("issue_number", "1"))),
        "{{ISSUE_DATE}}": esc(issue_date),
        "{{READ_MINUTES}}": str(read_minutes),
        "{{SECTION_COUNT}}": str(len(non_empty)),
        "{{STORY_COUNT}}": str(story_count),
        "{{SOURCES_META}}": esc(sources_meta),
        "{{SOURCES_FOOTER}}": esc(sources_footer),
        "{{LEDE}}": esc(lede_text),
        "{{TOC}}": toc_html,
        "{{SECTIONS}}": sections_html,
    }

    out = template
    for token, value in replacements.items():
        out = out.replace(token, value)

    output_path = args.output or config.get("output_path") or "newsletter.html"
    output_path = expand(output_path)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    Path(output_path).write_text(out)

    print(f"Wrote {output_path}")
    print(f"  sections rendered: {len(non_empty)}")
    print(f"  stories (ex-deep): {story_count}")
    print(f"  read minutes:      {read_minutes}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
