"""Rewrite the data tables in the markdown docs from ``data/``.

The docs and the data tell the same story, so the tables are generated and the
prose is not. A markdown file marks a generated region with:

    <!-- BEGIN GENERATED: name -->
    ...whatever was generated last time...
    <!-- END GENERATED: name -->

``python3 scripts/make_docs.py`` rewrites every region in place;
``python3 scripts/make_docs.py --check`` exits non-zero when a file is stale,
which is what ``make test`` runs so a doc cannot drift from the data.

Prose around a region stays hand-written. If a sentence belongs in a table,
put the fact in ``data/`` and print it from here.
"""

import os
import sys

import calculate
import catalog
import make_reports

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = os.path.join(ROOT_DIR, "README.md")
PRICING_DOC = os.path.join(ROOT_DIR, "docs", "ai_pricing_comparison.md")
REPORTS_README = os.path.join(ROOT_DIR, "reports", "README.md")

# Research that answers a question but is not a CSV download.
RESEARCH_DOCS = [
    ("docs/research/coding-model-benchmarks.md",
     "Measured coding benchmark comparison with sources, retrieval dates, and "
     "the update method"),
    ("docs/research/benchmark-categories.md",
     "Sources, licences and coverage for the picker's benchmark categories "
     "(coding, reasoning, math, knowledge, agentic)"),
]

BEGIN = "<!-- BEGIN GENERATED: {} -->"
END = "<!-- END GENERATED: {} -->"

# Which quota basis puts a plan in which README table.
PUBLISHED_REQUEST = "published_request"
ESTIMATED = ("published_model_estimate", "published_range_lower_bound",
             "benchmark_request", "benchmark_credits", "benchmark_tokens",
             "credit_allowance")
NOT_RANKED = ("variable_usage", "variable_compute", "energy", "concurrency",
              "unlimited_usage")


def money(value):
    """$20 or $6.99, never $20.00."""
    if value is None:
        return ""
    if abs(value - round(value)) < 0.005:
        return f"${value:,.0f}"
    return f"${value:,.2f}"


def per_token_price(value):
    """A per-token price readably: $0.000002, $0.0000002."""
    text = f"{value:.9f}".rstrip("0")
    if text.endswith("."):
        text += "0"
    return f"${text}"


def price(value):
    """A per-million-token price: 0.22, 0.007, 1.32 - no trailing zeros."""
    text = f"{value:,.4f}".rstrip("0").rstrip(".")
    return f"${text}"


def brief(text, limit=170):
    """The first sentence of a note, short enough for a table cell."""
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    for stop in (". ", "; "):
        if stop in cut:
            cut = cut[:cut.rindex(stop) + 1]
            break
    else:
        cut = cut[:cut.rindex(" ")] if " " in cut else cut
    return cut.rstrip() + ("…" if cut.rstrip().endswith((".",";")) is False else "")


def cell(text):
    """A markdown table cell: no newlines, no column breaks."""
    return " ".join(str(text or "").split()).replace("|", "\\|")


def count(value, unit=""):
    """1,900 or 55: thousands separators, no trailing .0 on a whole number."""
    if not isinstance(value, (int, float)):
        return ""
    if float(value).is_integer():
        return f"{int(value):,}{unit}"
    return f"{value:,}{unit}"


def _rows(plan):
    return catalog.plan(plan["id"])["rows"]


def _values(plan, field):
    """Distinct published values of one field across the plan's rows."""
    seen = []
    for row in _rows(plan):
        value = row.get(field)
        if value is not None and value not in seen:
            seen.append(value)
    return seen


def _span(values, fmt=count):
    """One value as-is, several as a range: '5-350' or '1,900'."""
    if not values:
        return ""
    if len(values) == 1:
        return fmt(values[0])
    return f"{fmt(min(values))}-{fmt(max(values))}"


def _window(values, window, fmt=count):
    span = _span(values, fmt)
    return f"{span}/{window}" if span else ""


def basis_cell(plan):
    """What the provider publishes for this plan, from the plan's own rows."""
    parts = []
    rows = _rows(plan)

    # A plan that prices model pools states one line per pool.
    if any(row.get("variant") for row in rows) and _values(plan, "limit_daily"):
        pieces = []
        for row in rows:
            if row.get("variant") and row.get("limit_daily") is not None:
                pool = row["variant"].split()[0]   # "small models" -> "small"
                pieces.append(f"{row['limit_daily']:,} {pool}")
        if pieces:
            parts.append(", ".join(pieces) + "/day")

    for field, window in (("limit_per_5h", "5h"), ("limit_weekly", "week"),
                          ("limit_monthly", "month"),
                          ("credit_limit_per_5h", "5h"),
                          ("credit_limit_weekly", "week"),
                          ("credit_limit_monthly", "month")):
        values = _values(plan, field)
        if not values:
            continue
        if field.startswith("credit_"):
            parts.append(_window(values, window) + " credits")
        else:
            parts.append(_window(values, window))
    if _values(plan, "limit_daily") and not any(r.get("variant") for r in rows):
        parts.append(_window(_values(plan, "limit_daily"), "day"))
    if _values(plan, "credits_monthly"):
        parts.append(_tokens(_values(plan, "credits_monthly")) + " monthly credits")
    if _values(plan, "credits_weekly"):
        parts.append(_span(_values(plan, "credits_weekly")) + "/week credits")
    if _values(plan, "credits_cny"):
        parts.append(f"CNY {_span(_values(plan, 'credits_cny'))} agent credits")
    if _values(plan, "tokens_daily"):
        parts.append(_tokens(_values(plan, "tokens_daily")) + "/day")
    if _values(plan, "tokens_monthly"):
        parts.append(_tokens(_values(plan, "tokens_monthly")) + "/month")
    if _values(plan, "benchmark_value_usd"):
        parts.append(_span(_values(plan, "benchmark_value_usd"), money)
                     + " of usage value")
    if _values(plan, "energy_kwh"):
        parts.append(_span(_values(plan, "energy_kwh")) + " kWh/month")
    if _values(plan, "concurrent_units"):
        parts.append(_span(_values(plan, "concurrent_units"))
                     + " concurrent requests")
    return "; ".join(part for part in parts if part) or "not published"


def _tokens(values):
    """20M, 1.6B: token allowances are large, so shorten them."""
    def fmt(value):
        for size, suffix in ((1_000_000_000, "B"), (1_000_000, "M"),
                             (1_000, "K")):
            if value >= size:
                short = value / size
                text = f"{short:.3g}"
                return f"{text}{suffix}"
        return f"{value:,}"
    if len(values) == 1:
        return fmt(values[0])
    return f"{fmt(min(values))}-{fmt(max(values))}"


def notes_cell(plan):
    """The plan's notes, plus any models it includes without a request count."""
    text = plan["notes"].strip()
    if text and not text.endswith("."):
        text += "."
    if plan["lineup_uncounted"]:
        text += (" Also included with unlimited usage: "
                 + ", ".join(plan["lineup_uncounted"]) + ".")
    return text


def lineup_cell(plan):
    if not plan["models"]:
        return "not published"
    text = f"{len(plan['models'])} model" + ("s" if len(plan["models"]) != 1 else "")
    if not plan["lineup_complete"]:
        text += " listed"
    return text


def by_basis(bases):
    return [p for p in catalog.plan_catalog() if p["quota_basis"] in bases]


def sorted_plans(plans):
    return sorted(plans, key=lambda p: (p["cost"] if p["cost"] is not None else 0,
                                        p["name"]))


def sources_for(plans):
    """Markdown links for the providers these plans come from."""
    providers = {}
    for plan in plans:
        if not plan["provider_id"]:
            continue
        record = catalog.provider(plan["provider_id"])
        providers[record["label"]] = record["source"]
    links = [f"[{label}]({url})" for label, url in sorted(providers.items())]
    return "Sources: " + ", ".join(links) + "." if links else ""


def table(header, aligns, rows):
    out = ["| " + " | ".join(header) + " |",
           "| " + " | ".join(aligns) + " |"]
    for row in rows:
        out.append("| " + " | ".join(cell(value) for value in row) + " |")
    return "\n".join(out)


# --- README regions --------------------------------------------------------

def render_capacity_assumptions():
    month = catalog.working_month()
    profile = catalog.request_profile()
    days = month["days_per_month"]
    hours = month["hours_per_day"]
    month_hours = days * hours
    return "\n".join([
        f"* **Working days per month**: {days}",
        f"* **Working hours per day**: {hours}",
        f"* **Working hours per month**: {month_hours}",
        f"* **5-hour blocks per month**: {month_hours / 5:g}",
        f"* **Working weeks per month**: {days / month['days_per_week']:g}",
        f"* **Tokens per benchmark request**: {catalog.tokens_per_request():,} "
        f"({profile['input_tokens']:,} input at {profile['cache_hit_rate']:.0%} "
        f"cache hit plus {profile['output_tokens']:,} output)",
    ])


def render_published_request_quotas():
    plans = sorted_plans(by_basis({PUBLISHED_REQUEST}))
    rows = [(p["name"], money(p["cost"]), basis_cell(p), p["notes"]) for p in plans]
    return table(["Plan", "Monthly Cost", "Published quota", "Notes"],
                 [":---", "---:", ":---", ":---"], rows) \
        + "\n\n" + sources_for(plans)


def render_benchmark_estimates():
    plans = sorted_plans(by_basis(set(ESTIMATED)))
    rows = [(p["name"], money(p["cost"]), basis_cell(p), brief(p["notes"]))
            for p in plans]
    return table(["Plan", "Monthly Cost", "Current basis", "Estimate caveat"],
                 [":---", "---:", ":---", ":---"], rows) \
        + "\n\n" + sources_for(plans)


def render_tracked_not_ranked():
    plans = sorted_plans(by_basis(set(NOT_RANKED)))
    rows = [(p["name"], money(p["cost"]), brief(p["notes"])) for p in plans]
    return table(["Plan", "Monthly Cost", "Published basis"],
                 [":---", "---:", ":---"], rows) \
        + "\n\n" + sources_for(plans)


def render_capacity_formulas():
    """The window-to-month arithmetic, with the assumptions filled in."""
    month = catalog.working_month()
    blocks = month["days_per_month"] * month["hours_per_day"] / 5
    weeks = month["days_per_month"] / month["days_per_week"]
    return "\n".join([
        "```text",
        f"5-hour capacity = 5-hour limit * {blocks:g}",
        f"weekly capacity = weekly limit * {weeks:g}",
        "monthly capacity = monthly limit",
        "```",
    ])


def render_benchmark_workload():
    """The benchmark request the calculator measures against."""
    profile = catalog.request_profile()
    bench = catalog.assumptions()["benchmark_model"]
    return "\n".join([
        f"* **Input tokens**: {profile['input_tokens']:,} per request",
        f"* **Output tokens**: {profile['output_tokens']:,} per request",
        f"* **Cache hit rate**: {profile['cache_hit_rate']:.0%} of input tokens",
        f"* **Total tokens for token allowances**: "
        f"{catalog.tokens_per_request():,} per request",
        "",
        f"Credits and dollar-value allowances use **{calculate.BENCHMARK_MODEL}** "
        f"direct API short-context prices: "
        f"${bench['prompt_price_per_token'] * 1e6:,.2f}/M input, "
        f"${bench['cached_prompt_price_per_token'] * 1e6:,.2f}/M cached input, and "
        f"${bench['completion_price_per_token'] * 1e6:,.2f}/M output. That produces "
        f"a benchmark direct-API request cost of approximately "
        f"**${calculate.BENCHMARK_REQUEST_COST:.4f}**.",
        "",
        "```text",
        "benchmark_cost = "
        f"({profile['input_tokens']:,} * {(1 - profile['cache_hit_rate']):.2f} * "
        f"{per_token_price(bench['prompt_price_per_token'])})",
        "                "
        f"+ ({profile['input_tokens']:,} * {profile['cache_hit_rate']:.2f} * "
        f"{per_token_price(bench['cached_prompt_price_per_token'])})",
        "                "
        f"+ ({profile['output_tokens']:,} * "
        f"{per_token_price(bench['completion_price_per_token'])})",
        "```",
    ])


def render_worst_case_costs():
    """The conservative scenario: same request, weaker cache hit rate."""
    profile = catalog.request_profile()
    return (
        f"With a conservative **{profile['worst_case_cache_hit_rate']:.0%} cache "
        f"hit rate** for the same request, the {calculate.BENCHMARK_MODEL} "
        f"reference prices give ${calculate.WORST_CASE_REQUEST_COST:.4f} per "
        f"request instead of the typical cached benchmark's "
        f"${calculate.BENCHMARK_REQUEST_COST:.4f}."
    )


# --- download link regions -------------------------------------------------

def render_decision_reports():
    """README table: one link per report CSV, then the research docs."""
    rows = [(f"[{name}](./reports/{name})", question)
            for name, question in make_reports.REPORT_INDEX]
    rows += [(f"[{path}](./{path})", question)
             for path, question in RESEARCH_DOCS]
    return table(["Report", "Question it answers"], [":---", ":---"], rows)


def render_report_downloads():
    """reports/README.md table: one link per report CSV in this directory."""
    rows = [(f"[{name}](./{name})", question)
            for name, question in make_reports.REPORT_INDEX]
    return table(["Report", "Question it answers"], [":---", ":---"], rows)


# --- pricing doc regions ---------------------------------------------------

def render_api_offers():
    """The hand-maintained API offers: prices per 1M tokens, by window."""
    rows = []
    for offer in catalog.api_offers():
        prices = offer["prices_per_million"]
        window = "Peak" if "(peak)" in offer["name"] else "Off-peak"
        rows.append((catalog.model(offer["model_id"])["name"], window,
                     price(prices["input"]), price(prices["cached_input"]),
                     price(prices["output"])))
    body = table(["Model", "Period", "Cache miss input", "Cache hit input", "Output"],
                 [":---", ":---", "---:", "---:", "---:"], rows)
    offers = catalog.api_offers()
    notes = sorted({offer["notes"] for offer in offers})
    links = sorted({(catalog.provider(offer["provider"])["label"],
                     offer["source"]) for offer in offers})
    source_line = "Source: " + ", ".join(f"[{label}]({url})" for label, url in links) + "."
    note_line = " ".join(notes)
    if note_line and not note_line.endswith("."):
        note_line += "."
    return body + "\n\n" + " ".join(part for part in (note_line, source_line) if part)


def render_subscription_plans():
    """One section per provider: its plans, prices, published basis, lineup."""
    plans = catalog.plan_catalog()
    providers = {}
    for plan in plans:
        providers.setdefault(plan["provider"] or plan["provider_id"], []).append(plan)

    blocks = []
    for provider in sorted(providers):
        group = sorted_plans(providers[provider])
        rows = [(p["name"], money(p["cost"]), basis_cell(p),
                 lineup_cell(p), notes_cell(p)) for p in group]
        source = sorted({catalog.provider(p["provider_id"])["source"]
                         for p in group if p["provider_id"]})
        retrieved = sorted({catalog.provider(p["provider_id"])["retrieved"]
                            for p in group if p["provider_id"]})
        caption = provider
        if retrieved:
            caption += f" (retrieved {', '.join(retrieved)})"
        blocks.append("\n".join([
            f"### {caption}",
            "",
            table(["Plan", "Monthly cost", "Published basis", "Model lineup", "Notes"],
                  [":---", "---:", ":---", ":---", ":---"], rows),
            "",
            "Source: " + ", ".join(f"[{provider}]({url})" for url in source) + ".",
        ]))
    return "\n\n".join(blocks)


REGIONS = [
    (README, "capacity-assumptions", render_capacity_assumptions),
    (README, "capacity-formulas", render_capacity_formulas),
    (README, "benchmark-workload", render_benchmark_workload),
    (README, "worst-case-costs", render_worst_case_costs),
    (README, "published-request-quotas", render_published_request_quotas),
    (README, "benchmark-estimates", render_benchmark_estimates),
    (README, "tracked-not-ranked", render_tracked_not_ranked),
    (README, "decision-reports", render_decision_reports),
    (REPORTS_README, "report-downloads", render_report_downloads),
    (PRICING_DOC, "api-offers", render_api_offers),
    (PRICING_DOC, "subscription-plans", render_subscription_plans),
]


def splice(text, name, body):
    """Replace one generated region, keeping everything around it."""
    begin, end = BEGIN.format(name), END.format(name)
    if begin not in text or end not in text:
        raise SystemExit(f"missing markers for '{name}': {begin} ... {end}")
    head, rest = text.split(begin, 1)
    _old, tail = rest.split(end, 1)
    return f"{head}{begin}\n\n{body}\n\n{end}{tail}"


def rewrite(check=False):
    """Update every region. Returns the list of files that were (or are) stale."""
    stale = []
    texts = {}
    for path, name, renderer in REGIONS:
        if path not in texts:
            with open(path, encoding="utf-8") as handle:
                texts[path] = handle.read()
        updated = splice(texts[path], name, renderer())
        if updated != texts[path]:
            stale.append((path, name))
            texts[path] = updated
    if not check:
        for path, text in texts.items():
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
    return stale


def main(argv):
    check = "--check" in argv
    stale = rewrite(check=check)
    if check:
        for path, name in stale:
            print(f"stale: {os.path.relpath(path, ROOT_DIR)} :: {name}")
        if stale:
            print("run: python3 scripts/make_docs.py")
            return 1
        print("docs are up to date")
        return 0
    for path, name in stale:
        print(f"updated {os.path.relpath(path, ROOT_DIR)} :: {name}")
    if not stale:
        print("docs are up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
