"""Assign a category to each item by interpreting the whole row.

Tags alone misclassify: insurance items often carry no "Insurance" tag, and
deliverables to an Administrative Agent under a financing agreement are lender
items even when tagged "Contract". So we read the compliance name, task name,
tags, contract type, and description together.

Categories: Contract Milestones, Lender Items, Insurance Milestones,
Tax Filings, Regulatory Deadlines, Other.
"""
import re

CONTRACT_MILESTONES = "Contract Milestones"
LENDER = "Lender Items"
INSURANCE = "Insurance Milestones"
TAX = "Tax Filings"
REGULATORY = "Regulatory Deadlines"
OTHER = "Other"

_REG_TAGS = ("nerc", "iso", "ferc", "eia", "mro", "gads", "cip", "prc")
_LENDER_HINTS = (
    "financing agreement",
    "administrative agent",
    "lender",
    "borrower",
    "merchant sweep",
)


def categorize(item):
    """Return the category string for an extracted Item."""
    blob = " ".join(
        str(x).lower()
        for x in (item.compliance, item.task, item.tags, item.contract_type, item.description)
        if x
    )
    tags = str(item.tags or "").lower()
    ctype = str(item.contract_type or "").lower()

    # Insurance is only reliably visible in the name/description.
    if re.search(r"\binsuranc|insurer\b", blob):
        return INSURANCE

    # Tax filings.
    if "tax" in tags or "property tax" in blob:
        return TAX

    # Lender / financing-agreement deliverables (even when tagged "Contract").
    if "financing agreement" in ctype or any(h in blob for h in _LENDER_HINTS):
        return LENDER

    # Regulatory: NERC / ISO / FERC-EIA / GADS / CIP / PRC families.
    if any(t in tags for t in _REG_TAGS) or any(
        re.search(rf"\b{t}\b", blob) for t in ("nerc", "gads", "eia", "cip", "prc")
    ):
        return REGULATORY

    # Anything else with a contract reference is a contract milestone.
    if item.contract_type or item.contract:
        return CONTRACT_MILESTONES

    return OTHER


def categorize_all(items):
    for item in items:
        item.category = categorize(item)
    return items
