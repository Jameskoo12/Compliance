# Weekly Compliance Tracker

Turn a compliance-grid export (`.xlsx`) into three polished, monochrome Word documents:

- **Compliance Brief** — an internal monthly lookahead, grouped by week then site, one line per item (exhaustive).
- **Overdue Report** — every item past its compliance deadline, with days overdue, owner, escalation, and requirement excerpt.
- **Team Newsletter** — a high-level, team-facing page with a per-site availability figure, an ops-health summary, a compliance-cycle narrative, and the top upcoming items.

Pure Python, one dependency footprint (`openpyxl` + `python-docx`), no external services.

## Install

```bash
git clone https://github.com/your-org/weekly-compliance-tracker.git
cd weekly-compliance-tracker
python -m pip install -e .
```

That installs a `compliance-tracker` command. (Or skip the install and run it in place with `python -m compliance_tracker …`.)

## Usage

**1. Discover the site names in your export** (they must match exactly):

```bash
compliance-tracker list-sites --export export.xlsx
```

**2. Build the brief and overdue report for a month:**

```bash
compliance-tracker run \
  --export export.xlsx \
  --year 2026 --month 8 \
  --sites "El Campo;Prospero I;Prospero II;1000 Mile Solar" \
  --outdir out
```

**3. Also build the newsletter** (it needs the ops/narrative prose, supplied as JSON — see `examples/newsletter_config.example.json`):

```bash
compliance-tracker run \
  --export export.xlsx \
  --year 2026 --month 8 \
  --sites "El Campo;Prospero I;Prospero II;1000 Mile Solar" \
  --newsletter-config newsletter_config.json \
  --outdir out
```

Omit `--year`/`--month` to use the current month. Use `--no-brief` or `--no-overdue` to skip a document.

## How selection works

Each run re-reads the raw export from scratch and prints a verification block (row counts, per-week totals, undated-item count) so the output is auditable. The pipeline:

1. **Site filter** — a row counts for a site if that site is an exact semicolon-separated token in the `Plants` column. Multi-plant rows attach to every tracked site they mention.
2. **Status split** — `Closed` is dropped; `Overdue` goes to the Overdue Report; everything else with a deadline in the month goes to the Brief.
3. **Month window** — the 1st through the true last day of the month. Weeks are days 1–7, 8–14, 15–21, and **22 through month-end** (the final week always extends to 28/29/30/31).
4. **Internal deadline** = compliance deadline − “Days before internal deadline” (falls back to “Days before deadline”).
5. **Categorization** (used in the Overdue Report) reads the whole row — compliance name, task name, tags, contract type, and description together — because tags alone misclassify (e.g. insurance items carry no “Insurance” tag; financing-agreement deliverables are lender items even when tagged “Contract”).

## Expected export columns

Matched by header name (order-independent): `Status`, `Compliance`, `Task Name`, `Current compliance deadline`, `Tags`, `Priority`, `Description`, `Responsibility`, `Days before internal deadline`, `Days before deadline`, `Escalation Manager`, `Contract`, `Contract Type`, `Plants`.

## Project layout

```
compliance_tracker/
  extract.py      read the export -> Item / MonthExtract
  categorize.py   full-row category assignment
  brief.py        Compliance Brief builder
  overdue.py      Overdue Report builder
  newsletter.py   Team Newsletter builder
  styling.py      shared monochrome docx styling
  cli.py          command-line interface
examples/
  newsletter_config.example.json
tests/
  test_extract.py
```

## Development

```bash
python -m pip install -e . pytest
pytest
```

## License

MIT — see [LICENSE](LICENSE).

