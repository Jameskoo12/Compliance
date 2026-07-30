"""Compliance Brief — internal monthly lookahead.

Grouped by week then site, exhaustive, one line per item:
    bold task name  ....................  due <date> · int <internal> · <escalation>
No status/owner/category/contract/description — this is the fast Monday-planning
view. Page count flexes with volume; a heavy month is two pages and that's fine.
"""
from datetime import datetime



from . import styling as S


def _fmt(date_str):
    y, m, d = date_str.split("-")
    return datetime(int(y), int(m), int(d)).strftime("%b %-d")


def build_brief(extract, out_path):
    doc = S.new_document()
    section = doc.sections[0]
    S.set_page(section, top=620, bottom=430, left=1080, right=1080)

    title = doc.add_paragraph()
    S.add_run(title, "Weekly Compliance Brief", size=14, bold=True)
    S.spacing(title, after=14)

    sub = doc.add_paragraph()
    S.add_run(
        sub,
        f"{extract.month_name} {extract.year}  ·  {' · '.join(extract.sites)}  ·  "
        f"{len(extract.upcoming)} items  ·  right col: due · int · escalation",
        size=6.5,
        color=S.MD,
    )
    S.spacing(sub, after=60)
    S.rule_below(sub, heavy=True)

    for week in (1, 2, 3, 4):
        rows = sorted(
            (i for i in extract.upcoming if i.week == week), key=lambda i: i.deadline
        )
        if not rows:  # skip empty weeks
            continue
        head = doc.add_paragraph()
        S.add_run(head, extract.week_labels[week], size=9, bold=True)
        S.spacing(head, before=70, after=14)
        S.rule_below(head, heavy=True)

        by_site = {}
        for item in rows:
            for site in item.sites:
                if site in extract.sites:
                    by_site.setdefault(site, []).append(item)

        for site in extract.sites:
            if site not in by_site:
                continue
            sh = doc.add_paragraph()
            S.add_run(sh, site, size=7.5, bold=True, color=S.DK)
            S.spacing(sh, before=44, after=12)
            S.rule_below(sh)

            for item in by_site[site]:
                right = "due " + _fmt(item.deadline)
                if item.internal:
                    right += "  ·  int " + _fmt(item.internal)
                right += "  ·  " + S.escalation(item.escalation)
                p = doc.add_paragraph()
                S.right_tab(p, section)
                S.add_run(p, item.display_name, size=8.5, bold=True)
                if item.priority == "High":
                    S.add_run(p, "  [HIGH]", size=7, bold=True)
                S.add_run(p, "\t" + right, size=7.5, color=S.DK)
                S.spacing(p, after=16)

    doc.save(out_path)
    return out_path
