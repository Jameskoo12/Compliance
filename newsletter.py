"""Command-line interface.

Examples
--------
Discover the site names in an export:
    compliance-tracker list-sites --export export.xlsx

Build the brief and overdue report for August 2026:
    compliance-tracker run --export export.xlsx --year 2026 --month 8 \\
        --sites "El Campo;Prospero I;Prospero II;1000 Mile Solar" --outdir out

Also build the newsletter (needs a config with the ops/narrative prose):
    compliance-tracker run --export export.xlsx --year 2026 --month 8 \\
        --sites "El Campo;Prospero I;Prospero II;1000 Mile Solar" \\
        --newsletter-config newsletter_config.json --outdir out
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from . import (
    build_brief,
    build_newsletter,
    build_overdue,
    categorize_all,
    extract_month,
    list_sites,
)


def _cmd_list_sites(args):
    for site, count in list_sites(args.export):
        print(f"{count:6d}  {site}")


def _cmd_run(args):
    year = args.year or dt.date.today().year
    month = args.month or dt.date.today().month
    sites = [s.strip() for s in args.sites.split(";") if s.strip()]
    if not sites:
        sys.exit("error: provide --sites, e.g. --sites \"El Campo;Prospero I\"")

    extract = extract_month(args.export, year, month, sites)
    categorize_all(extract.upcoming)
    categorize_all(extract.overdue)

    # Verification recomputed from the raw export — printed so a run is auditable.
    from collections import Counter

    print("=== Verification (recomputed from raw export) ===")
    print(f"raw rows: {extract.raw_rows}  |  rows with no tracked site: {extract.excluded_no_site}")
    print(f"upcoming in {extract.month_name} {extract.year}: {len(extract.upcoming)}  "
          f"by week: {dict(sorted(Counter(i.week for i in extract.upcoming).items()))}")
    print(f"overdue: {len(extract.overdue)}")
    if extract.undated_in_compliance:
        print(f"NOTE: {extract.undated_in_compliance} in-compliance items have no deadline "
              f"and are not shown in the brief.")

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    stamp = f"{extract.year}-{extract.month:02d}"
    produced = []

    if not args.no_brief:
        p = outdir / f"Compliance Brief {stamp}.docx"
        build_brief(extract, str(p))
        produced.append(p)

    if not args.no_overdue:
        p = outdir / f"Overdue Report {stamp}.docx"
        build_overdue(extract, str(p), as_of=dt.datetime.now())
        produced.append(p)

    if args.newsletter_config:
        config = json.loads(Path(args.newsletter_config).read_text())
        p = outdir / f"Team Newsletter {stamp}.docx"
        build_newsletter(extract, config, str(p))
        produced.append(p)
    elif not args.no_brief or not args.no_overdue:
        print("(newsletter skipped — pass --newsletter-config to build it)")

    print("\nWrote:")
    for p in produced:
        print(f"  {p}")


def build_parser():
    parser = argparse.ArgumentParser(
        prog="compliance-tracker",
        description="Turn a compliance grid export into a Compliance Brief, "
        "Overdue Report, and Team Newsletter.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    ls = sub.add_parser("list-sites", help="List site names found in the export's Plants column")
    ls.add_argument("--export", required=True, help="Path to the compliance grid .xlsx")
    ls.set_defaults(func=_cmd_list_sites)

    run = sub.add_parser("run", help="Build the documents")
    run.add_argument("--export", required=True, help="Path to the compliance grid .xlsx")
    run.add_argument("--year", type=int, help="Reporting year (default: current)")
    run.add_argument("--month", type=int, help="Reporting month 1-12 (default: current)")
    run.add_argument("--sites", default="", help='Semicolon-separated site names (exact match)')
    run.add_argument("--newsletter-config", help="JSON config with ops/narrative prose; builds the newsletter")
    run.add_argument("--outdir", default="out", help="Output directory (default: ./out)")
    run.add_argument("--no-brief", action="store_true", help="Skip the Compliance Brief")
    run.add_argument("--no-overdue", action="store_true", help="Skip the Overdue Report")
    run.set_defaults(func=_cmd_run)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
