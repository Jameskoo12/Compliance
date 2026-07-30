"""Team Newsletter — high-level, team-facing.

Per site: an optional bold leading availability figure + ops-health sentence,
an optional compliance-narrative paragraph, then a top-5 dated "Coming up" list
(auto-generated, deduped by task name).

The ops-health and narrative prose can't be derived mechanically — they read the
uploaded ops extract and summarize the month. So they're supplied through a small
JSON config (see examples/newsletter_config.example.json). Everything else is
generated from the compliance extract.
"""
from datetime import datetime


from docx.shared import Twips

from . import styling as S


def _fmt(date_str):
    y, m, d = date_str.split("-")
    return datetime(int(y), int(m), int(d)).strftime("%b %-d")


def _top_items(extract, site, limit=5):
    items = sorted(
        (i for i in extract.upcoming if site in i.sites), key=lambda i: i.deadline
    )
    seen, out = set(), []
    for item in items:
        key = item.display_name.split(" - ")[0].strip()
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
        if len(out) == limit:
            break
    return out


def build_newsletter(extract, config, out_path):
    """`config` is a dict: title, subtitle, footer, and sites[].

    Each entry in sites[] = {name, avail?, ops?, narrative?}. Sites not listed in
    the config still render from the extract with just their "Coming up" list.
    """
    doc = S.new_document()
    section = doc.sections[0]
    S.set_page(section, top=1000, bottom=900, left=1300, right=1300)

    title = doc.add_paragraph()
    S.add_run(title, config.get("title", "Team Newsletter"), size=16, bold=True)
    S.spacing(title, after=30)

    sub = doc.add_paragraph()
    S.add_run(sub, config.get("subtitle", ""), size=7.5, color=S.MD)
    S.spacing(sub, after=220)
    S.rule_below(sub, heavy=True)

    cfg_by_name = {s["name"]: s for s in config.get("sites", [])}
    # Preserve the config's ordering, then any extract sites not in the config.
    ordered = [s["name"] for s in config.get("sites", [])]
    for site in extract.sites:
        if site not in ordered:
            ordered.append(site)

    for name in ordered:
        s = cfg_by_name.get(name, {"name": name})
        head = doc.add_paragraph()
        S.add_run(head, name, size=9.5, bold=True)
        S.spacing(head, before=200, after=50)
        S.rule_below(head)

        if s.get("avail") or s.get("ops"):
            p = doc.add_paragraph()
            if s.get("avail"):
                S.add_run(p, s["avail"] + ".  ", size=9, bold=True)
            if s.get("ops"):
                S.add_run(p, s["ops"], size=8.5)
            S.spacing(p, after=90)

        if s.get("narrative"):
            np = doc.add_paragraph()
            S.add_run(np, s["narrative"], size=8.5)
            S.spacing(np, after=90)

        items = _top_items(extract, name)
        if items:
            cu = doc.add_paragraph()
            S.add_run(cu, "Coming up:", size=8, bold=True)
            S.spacing(cu, after=40)
            for item in items:
                p = doc.add_paragraph()
                S.right_tab(p, section)
                p.paragraph_format.left_indent = Twips(180)
                S.add_run(p, item.display_name, size=7.5, color=S.DK)
                S.add_run(p, "\t" + _fmt(item.deadline), size=7.5, bold=True)
                S.spacing(p, after=28)

    if config.get("footer"):
        foot = doc.add_paragraph()
        S.add_run(foot, config["footer"], size=6.5, italic=True, color=S.LT)
        S.spacing(foot, before=200)
        S.rule_above(foot)

    doc.save(out_path)
    return out_path
