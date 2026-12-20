#!/usr/bin/env python3
"""Pull the Ollama Cloud Pro monthly price.

The pricing page is static HTML. Only the Pro plan is tracked as a plan (the
other tiers are not in data/plans.json). Run directly:
python3 providers/ollama/pull.py
"""

import os
import re
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS_DIR = os.path.join(ROOT_DIR, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import provider_pull as pp

PROVIDER = "ollama"
FETCH_CHAIN = ("http",)  # verified 2026-12-20: static HTML, no bot wall


def parse(source):
    """Parse the Ollama pricing page into observed plan facts."""
    text = pp.html_to_text(source)
    match = re.search(
        r"\bPro\s+Yearly\s+Monthly\b.*?\$\s*([\d.,]+)\s*/month\s+\$\s*([\d.,]+)\s*/month",
        text, re.S)
    if not match:
        raise ValueError("Pro monthly price not found on the page")
    monthly = float(match.group(2).replace(",", ""))
    return {"plans": {"ollama-cloud-pro": {"cost": monthly}}}


def main():
    url = pp.source_url(PROVIDER)
    try:
        body, fetcher = pp.fetch_page(url, PROVIDER, FETCH_CHAIN)
        observed = parse(body)
    except (pp.FetchError, ValueError) as exc:
        pp.emit(pp.result_payload(
            PROVIDER, "needs_review", notes=str(exc)))
        return
    diffs = pp.compare_plans(PROVIDER, observed)
    status = "changed" if diffs else "unchanged"
    pp.emit(pp.result_payload(
        PROVIDER, status, fetcher=fetcher, diffs=diffs,
        observed=observed))


if __name__ == "__main__":
    main()
