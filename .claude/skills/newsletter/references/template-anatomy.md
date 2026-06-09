# Template anatomy

`template.html` is the v3 newsletter scaffold with substitution tokens. `render.py` does plain string replacement — no Jinja, no escaping logic beyond `html.escape` on user-supplied text inside helpers.

## Tokens

| Token | What goes here | Source |
| --- | --- | --- |
| `{{TITLE}}` | Newsletter name (e.g. "Data Center Weekly") | `config.title` |
| `{{ISSUE_NUMBER}}` | Integer or string ("12", "12.1") | `config.issue_number` |
| `{{ISSUE_DATE}}` | Long-form date ("June 9, 2026") | `config.date` (or today, if "auto") |
| `{{READ_MINUTES}}` | Integer, ~200 wpm of all dek+hed text | computed |
| `{{SECTION_COUNT}}` | Count of non-empty sections rendered | computed |
| `{{STORY_COUNT}}` | All leads+stories, excluding the `deep` section | computed |
| `{{SOURCES_META}}` | Compact source list shown in the meta-bar | `config.sources_label` |
| `{{SOURCES_FOOTER}}` | Footer source list (defaults to same as meta) | `config.sources_footer` |
| `{{LEDE}}` | One-paragraph editor's note | `stories.lede` (or empty if "auto" produced nothing) |
| `{{TOC}}` | `<a class="toc-item">` chips, one per non-empty section | computed |
| `{{SECTIONS}}` | The whole stack of `<section>` blocks | computed |

## Section block shape

For each non-empty config section, `render.py` emits:

```html
<section class="section" id="{id}" aria-labelledby="{id}-heading">
  <div class="section-header">
    <span class="section-tag tag-{palette}" id="{id}-heading">{label}</span>
    <span class="story-count">{N} stories</span>
  </div>
  <!-- optional lead-story card -->
  <article class="lead-story">…</article>
  <!-- N story cards -->
  <article class="story">…</article>
</section>
```

For `kind: "numbers"`:

```html
<section class="section" id="{id}" aria-labelledby="{id}-heading">
  <div class="section-header">
    <span class="section-tag tag-{palette}" id="{id}-heading">{label}</span>
  </div>
  <div class="numbers-row" role="list">
    <div class="num-card">…</div>
  </div>
</section>
```

## What NOT to do

- **Don't add inline styles** outside the existing classes. The template ships with intentional color/spacing tokens.
- **Don't invent new palette slugs** without also extending the CSS — `tag-foo` and `bar-foo` must both exist.
- **Don't break the `{{SECTIONS}}` placeholder** by editing surrounding markup. The render script does a plain string replace; if the placeholder is missing it errors out.
- **Don't link-wrap deks or sources** — the design only links the hed.
- **Don't pluralize `story-count` by hand** — render.py does "1 story" vs "N stories".
