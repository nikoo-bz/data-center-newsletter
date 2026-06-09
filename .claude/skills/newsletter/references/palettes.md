# Section palettes

The template ships with 8 predefined color palettes. Each `config.sections[].palette` must be one of these slugs. They correspond to CSS classes `tag-{slug}` (the section header pill) and `bar-{slug}` (the accent bar on each story card).

| Slug | Suggested use | Tag bg / text / border | Bar |
| --- | --- | --- | --- |
| `infra` | Infrastructure & Capacity, campus buildouts, regional supply | `#E1F5EE` / `#085041` / `#0F6E56` | `#0F6E56` (green) |
| `deals` | M&A, fundraising, IPOs, JVs, REIT activity | `#E6F1FB` / `#0C447C` / `#185FA5` | `#185FA5` (blue) |
| `power` | Grid, generation, transmission, battery storage, cooling power | `#FAEEDA` / `#633806` / `#854F0B` | `#854F0B` (amber) |
| `chips` | Silicon, accelerators, hardware reference architectures | `#EEEDFE` / `#3C3489` / `#534AB7` | `#534AB7` (purple) |
| `policy` | Regulation, zoning, court rulings, bans, lobbying | `#FAECE7` / `#712B13` / `#993C1D` | `#993C1D` (red) |
| `people` | Hires, departures, exec moves, team growth | `#FBEAF0` / `#72243E` / `#993556` | `#993556` (magenta) |
| `numbers` | Metric cards section (no story cards) | `#F1EFE8` / `#444441` / `#5F5E5A` | n/a |
| `deep` | Longreads, analysis pieces, "deep articles" callouts | `#E6F1FB` / `#0C447C` / `#185FA5` | `#185FA5` (blue) |

Notes:

- `deep` shares blues with `deals` by design — they read as more analytical sections.
- A section can use the same palette as another section; the slug is just the visual key.
- To add a new palette, you must extend the CSS in `template.html` with `.tag-<slug>` and `.bar-<slug>` rules. Do not invent slugs the CSS doesn't define.
- `numbers` palette is only meaningful when the section's `kind` is `"numbers"`.
