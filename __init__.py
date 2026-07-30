"""Overdue Report — every item past its compliance deadline.

Grouped by site, oldest first. Each item shows days overdue, owner, escalation,
contract reference, category (assigned by full-row interpretation), and a short
requirement excerpt.
"""
from datetime import datetime



from . import styling as S


def _fmt(date_str):
    y, m, d = date_str.split("-")
    return datetime(int(y), int(m), int(d)).strftime("%b %-d, %Y")


def _days_over(date_str, as_of):
    y, m, d = date_str.split("-")
    return (as_of - datetime(int(y), int(m), int(d))).days


def _excerpt(text, limit=140):
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0] + "…"


def build_overdue(extract, out_path, as_of=None):
    as_of = as_of or datetime.now()
    doc = S.new_document()
    section = doc.sections[0]
    S.set_page(section, top=1000, bottom=1000, left=1250, right=1250)

    title = doc.add_paragraph()
    S.add_run(title, "Overdue Compliance Items", size=15, bold=True)
    S.spacing(title, after=30)

    sub = doc.add_paragraph()
    S.add_run(
        sub,
        f"{len(extract.overdue)} items past their compliance deadline  ·  "
        f"{', '.join(extract.sites)}",
        size=7.5,
        color=S.MD,
    )
    S.spacing(sub, after=200)
    S.rule_below(sub, heavy=True)

    by_site = {}
    for item in sorted(extract.overdue, key=lambda i: i.deadline or ""):
        for site in item.sites:
            by_site.setdefault(site, []).append(item)

    for site, items in by_site.items():
        sh = doc.add_paragraph()
        S.add_run(sh, site, size=8, bold=True, color=S.DK)
        S.spacing(sh, before=120, after=40)
        S.rule_below(sh)

        for item in items:
            line1 = doc.add_paragraph()
            S.right_tab(line1, section)
            S.add_run(line1, item.display_name, size=8.5, bold=True)
            if item.deadline:
                S.add_run(line1, f"\t{_days_over(item.deadline, as_of)} days overdue", size=7.5, bold=True)
            S.spacing(line1, before=70, after=10)

            line2 = doc.add_paragraph()
            S.right_tab(line2, section)
            S.add_run(
                line2,
                f"Owner: {item.owner or '—'}    ·    Escalation: {item.escalation or '—'}",
                size=7,
                color=S.DK,
            )
            if item.deadline:
                S.add_run(line2, "\tdue " + _fmt(item.deadline), size=7, color=S.DK)
            S.spacing(line2, after=10)

            meta = "  ·  ".join(
                part
                for part in (
                    ": ".join(x for x in (item.contract_type, item.contract) if x),
                    item.category,
                )
                if part
            )
            if meta:
                mp = doc.add_paragraph()
                S.add_run(mp, meta, size=7, color=S.MD)
                S.spacing(mp, after=(10 if item.description else 60))
            if item.description:
                dp = doc.add_paragraph()
                S.add_run(dp, _excerpt(item.description), size=7, italic=True, color=S.LT)
                S.spacing(dp, after=60)

    foot = doc.add_paragraph()
    S.add_run(
        foot,
        "Items remain on this report until marked Closed or brought back into "
        "compliance in the compliance system.",
        size=6.5,
        italic=True,
        color=S.LT,
    )
    S.spacing(foot, before=200)
    S.rule_above(foot)

    doc.save(out_path)
    return out_path
