"""Read a compliance grid export and produce the month's item set.

Always call this against the raw export on every run. It matches columns by
header name (order-independent) and recomputes everything from scratch, so a
stale intermediate can never silently truncate the data.
"""
from __future__ import annotations

import calendar
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta

import openpyxl

DATE_FORMATS = ("%d %b %Y", "%Y-%m-%d", "%m/%d/%Y")


def parse_date(value):
    if isinstance(value, datetime):
        return value
    if value is None:
        return None
    text = str(value).strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


@dataclass
class Item:
    status: str = ""
    compliance: str = ""
    task: str = ""
    deadline: str | None = None          # YYYY-MM-DD
    internal: str | None = None          # YYYY-MM-DD
    priority: str = ""
    owner: str = ""
    escalation: str = ""
    contract: str = ""
    contract_type: str = ""
    tags: str = ""
    description: str = ""
    sites: list[str] = field(default_factory=list)
    week: int | None = None
    category: str | None = None

    @property
    def display_name(self) -> str:
        return self.task if (self.task and self.task != self.compliance) else self.compliance


@dataclass
class MonthExtract:
    year: int
    month: int
    sites: list[str]
    window_start: str
    window_end: str
    week_labels: dict[int, str]
    upcoming: list[Item]
    overdue: list[Item]
    raw_rows: int
    excluded_no_site: int
    undated_in_compliance: int

    @property
    def month_name(self) -> str:
        return calendar.month_name[self.month]


def _header_index(headers):
    lookup = {h.strip().lower(): i for i, h in enumerate(headers) if h}

    def find(*names):
        for n in names:
            if n.lower() in lookup:
                return lookup[n.lower()]
        return None

    return find


def list_sites(path):
    """Return [(site, row_count), ...] discovered in the Plants column, most common first."""
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[wb.sheetnames[0]]
    rows = list(ws.iter_rows(values_only=True))
    find = _header_index([str(h) if h else "" for h in rows[0]])
    plants = find("plants")
    counts = {}
    if plants is not None:
        for r in rows[1:]:
            cell = r[plants]
            if cell:
                for token in str(cell).split(";"):
                    token = token.strip()
                    counts[token] = counts.get(token, 0) + 1
    return sorted(counts.items(), key=lambda kv: kv[1], reverse=True)


def _week_of(day):
    # Weeks 1-3 are 7-day blocks; the final week always extends to the true month end.
    return 1 if day <= 7 else 2 if day <= 14 else 3 if day <= 21 else 4


def extract_month(path, year, month, sites):
    """Filter the raw export to one calendar month for the given sites."""
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[wb.sheetnames[0]]
    rows = list(ws.iter_rows(values_only=True))
    headers = [str(h) if h else "" for h in rows[0]]
    find = _header_index(headers)
    col = {
        "status": find("status"),
        "compliance": find("compliance"),
        "task": find("task name"),
        "deadline": find("current compliance deadline"),
        "tags": find("tags"),
        "priority": find("priority"),
        "desc": find("description"),
        "owner": find("responsibility"),
        "days_int": find("days before internal deadline"),
        "days": find("days before deadline"),
        "esc": find("escalation manager"),
        "contract": find("contract"),
        "ctype": find("contract type"),
        "plants": find("plants"),
    }
    missing = [k for k, v in col.items() if v is None]
    if missing:
        raise ValueError(
            f"Export is missing expected columns: {missing}. Headers found: {headers}"
        )

    def g(row, key):
        return row[col[key]]

    def sites_of(cell):
        if not cell:
            return []
        tokens = [p.strip() for p in str(cell).split(";")]
        return [s for s in sites if s in tokens]

    first = datetime(year, month, 1)
    last_day = calendar.monthrange(year, month)[1]
    last = datetime(year, month, last_day)

    data = rows[1:]
    upcoming, overdue = [], []
    excluded_no_site = 0
    undated = 0

    for r in data:
        matched = sites_of(g(r, "plants"))
        if not matched:
            excluded_no_site += 1
            continue
        status = g(r, "status")
        deadline = parse_date(g(r, "deadline"))
        if status not in ("Closed", "Overdue") and not deadline:
            undated += 1
        days = g(r, "days_int")
        if not isinstance(days, (int, float)):
            days = g(r, "days")
        internal = (
            (deadline - timedelta(days=int(days))).strftime("%Y-%m-%d")
            if (deadline and isinstance(days, (int, float)))
            else None
        )
        item = Item(
            status=status or "",
            compliance=g(r, "compliance") or "",
            task=g(r, "task") or "",
            deadline=deadline.strftime("%Y-%m-%d") if deadline else None,
            internal=internal,
            priority=g(r, "priority") or "",
            owner=g(r, "owner") or "",
            escalation=g(r, "esc") or "",
            contract=g(r, "contract") or "",
            contract_type=(str(g(r, "ctype")).strip() if g(r, "ctype") else ""),
            tags=g(r, "tags") or "",
            description=re.sub(r"\s+", " ", str(g(r, "desc") or "")).strip()[:300],
            sites=matched,
        )
        if status == "Overdue":
            overdue.append(item)
        elif status != "Closed" and deadline and first <= deadline <= last:
            item.week = _week_of(deadline.day)
            upcoming.append(item)

    mn = calendar.month_abbr[month]
    week_labels = {}
    for w in (1, 2, 3, 4):
        start, end = ((w - 1) * 7 + 1, w * 7) if w < 4 else (22, last_day)
        week_labels[w] = f"Week {w}    {mn} {start} – {mn} {end}"

    return MonthExtract(
        year=year,
        month=month,
        sites=list(sites),
        window_start=first.strftime("%Y-%m-%d"),
        window_end=last.strftime("%Y-%m-%d"),
        week_labels=week_labels,
        upcoming=upcoming,
        overdue=overdue,
        raw_rows=len(data),
        excluded_no_site=excluded_no_site,
        undated_in_compliance=undated,
    )
