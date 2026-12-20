#!/usr/bin/env python
"""Derive small decision-support CSVs from subscription_vs_api_comparison.csv.

Each report is a small, self-contained CSV aimed at one common question.
Run:  python3 scripts/make_reports.py   (or: make reports)
"""

import csv
import json
import os
import re
from datetime import date

import audit
import calculate
import catalog

# Inputs and outputs live at the repo root regardless of the caller's cwd.
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data")
PARENT_CSV = os.path.join(ROOT_DIR, "subscription_vs_api_comparison.csv")
CACHE_FILE = os.path.join(ROOT_DIR, "openrouter_cache.json")
ENDPOINTS_CACHE_FILE = os.path.join(ROOT_DIR, "openrouter_endpoints_cache.json")
REPORTS_DIR = os.path.join(ROOT_DIR, "reports")

# Benchmark request profile and working month come from data/assumptions.json.
_PROFILE = catalog.request_profile()
BENCH_INPUT_TOKENS = _PROFILE["input_tokens"]
BENCH_OUTPUT_TOKENS = _PROFILE["output_tokens"]
BENCH_CACHE_HIT_RATE = _PROFILE["cache_hit_rate"]
BENCH_TOKENS_PER_REQUEST = catalog.tokens_per_request()

_MONTH = catalog.working_month()
WORKING_DAYS_PER_MONTH = _MONTH["days_per_month"]
HOURS_PER_WORKDAY = _MONTH["hours_per_day"]
DAYS_PER_WEEK = _MONTH["days_per_week"]  # 22 working days / 5 days per week = 4.4 weeks

# Two neighbouring plans are treated as the same value when the better rate saves less
# than this many dollars a month at the cheaper plan's price:
#   waste = cheaper_cost * (1 - cheaper_value / better_value)
# So "returns 99.998% of the best rate, which at $9/month is 2 hundredths of a cent" is a
# tie and the cheaper plan is listed first, while a rate gap worth real money is not.
# Measuring the window in monthly dollars keeps it self-scaling: it absorbs rounding
# artifacts (Synthetic Go's 243,898,333 tokens/$ vs Standard's 243,902,400) and still
# separates rates that genuinely differ, which a fixed percentage window does not
# (a 33% window merges Synthetic with OpenCode Go, which really is 12% better per dollar).
VALUE_TIE_WASTE_USD = catalog.assumptions()["value_tie_waste_usd"]

# Every report this script derives, in the order the docs list them, with the
# question it answers. make_docs.py renders the download links from this list,
# so a published report cannot exist without a link to it.
REPORT_INDEX = [
    ("coding_subscription_picks.csv",
     "Two coding plan suggestions within a $50/month budget (inclusive): one built "
     "on the best flash coding models, one on the strongest coding models?"),
    ("model_coding_leaderboard.csv",
     "Every model on every subscription up to $50/month (inclusive) with its "
     "measured coding score, evidence grade, and tier?"),
    ("coding_plan_value.csv",
     "For each provider, which tier is the best value per dollar - and does a "
     "bigger tier buy more capacity at a *worse* rate?"),
    ("budget_tiers.csv",
     "Best options at fixed $0-$200 monthly budgets?"),
    ("subscription_value_ranking.csv",
     "Which paid plan gives the most benchmark tokens per dollar?"),
    ("subscription_worst_case_ranking.csv",
     "Same, under the conservative 50%-cache scenario?"),
    ("model_value_ranking.csv",
     "For each model, which plan or API offers the best rate?"),
    ("subscription_vs_api_break_even.csv",
     "At what monthly usage does a subscription beat same-model API pay-per-use?"),
    ("best_case_ranking.csv",
     "Best-case cost per request (API with 100% cache hits vs fixed subscription "
     "quotas)?"),
    ("rate_limit_bottlenecks.csv",
     "Which quota window (5-hour/weekly/monthly/daily) binds each plan?"),
    ("data_gaps.csv",
     "Which facts are missing (price, benchmark, rate limit, lineup) and why no "
     "public source has them?"),
    ("data_freshness.csv",
     "How old is each provider's pricing data, and which providers are stale?"),
]

COL = {
    "solution": "Solution",
    "type": "Type",
    "model": "Model",
    "plan_id": "Plan ID",
    "provider_id": "Provider ID",
    "model_id": "Model ID",
    "cost": "Monthly Cost ($)",
    "basis": "Quota Basis",
    "estimate": "Estimate",
    "notes": "Notes",
    "eff_cap": "Effective Monthly Capacity",
    "pub_cpr": "Cost per Request ($) - exact/comparable",
    "b_req": "Benchmark Monthly Requests",
    "b_cpr": "Benchmark Cost per Request ($)",
    "b_tok": "Benchmark Monthly Tokens",
    "w_req": "Worst-case Monthly Requests",
    "w_cpr": "Worst-case Cost per Request ($)",
    "w_tok": "Worst-case Monthly Tokens",
    "cap_5h": "5-hour Monthly Capacity",
    "cap_wk": "Weekly Monthly Capacity",
    "cap_mo": "Monthly Capacity",
    "cap_dy": "Daily Monthly Capacity",
    "lim_5h": "5-hour Limit",
    "lim_wk": "Weekly Limit",
    "lim_mo": "Monthly Limit",
    "lim_dy": "Daily Limit",
}


def load_rows():
    with open(PARENT_CSV, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fnum(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def provider_of(name):
    """Provider label for a product name, from data/providers.json."""
    return catalog.provider_of(name)


def provider_label_of_row(row):
    """Provider label for a master-CSV row: its id column, else a name guess."""
    provider_id = row.get(COL["provider_id"], "").strip()
    if provider_id:
        return catalog.provider_label(provider_id)
    return provider_of(row[COL["solution"]])


def short_notes(notes, limit=110):
    notes = (notes or "").strip()
    if len(notes) <= limit:
        return notes
    return notes[: limit - 1].rstrip() + "\u2026"


def norm_model(name):
    """Normalize a model id/display name for grouping across sources."""
    return catalog.norm(name)


def sub_model_key(row, known_keys):
    """Model grouping key for a subscription row: its model id, or None."""
    model_id = row.get(COL["model_id"], "").strip()
    if not model_id:
        return None
    key = norm_model(model_id)
    return key if key in known_keys else None


def api_model_key(row):
    """Model grouping key for an API row, or None."""
    model_id = row.get(COL["model_id"], "").strip()
    if model_id:
        return catalog.norm(model_id)
    model = row[COL["model"]].strip()
    return catalog.norm(model) if model else None


def load_openrouter_endpoints():
    """Per-provider OpenRouter prices by model id; {} when the cache is absent."""
    if not os.path.exists(ENDPOINTS_CACHE_FILE):
        return {}
    with open(ENDPOINTS_CACHE_FILE, encoding="utf-8") as handle:
        return json.load(handle)


def endpoint_cost_per_request(endpoint):
    """One benchmark request at an endpoint's published rates."""
    pricing = {"prompt": endpoint.get("prompt"),
               "completion": endpoint.get("completion")}
    if endpoint.get("input_cache_read") is not None:
        pricing["prompt_cached"] = endpoint["input_cache_read"]
    return calculate.calculate_api_cost_per_request(pricing)


def endpoint_offering_name(model_name, endpoint, duplicate_provider):
    """'ModelRun: DeepSeek V4.1 Flash 1214 (fp4)', the tag when the provider repeats."""
    quant = (endpoint.get("quantization") or "").lower()
    if duplicate_provider:
        suffix = endpoint.get("tag") or quant
    else:
        suffix = quant if quant and quant != "unknown" else ""
    label = endpoint.get("provider") or "OpenRouter"
    return f"{label}: {model_name}" + (f" ({suffix})" if suffix else "")


def subscription_ranking(rows, fields, label, allow_published_fallback, outfile,
                         metric_label_prefix=""):
    """Generic subscription value ranking.

    fields: dict with keys req/cpr/tok pointing at parent-CSV column names.
    Ranks paid plans by Value per $ descending (tokens per $, or requests
    per $ when only a published request quota exists), lists free tiers and
    unrankable plans separately.
    """
    subs = [r for r in rows if r[COL["type"]] == "Subscription"]
    ranked, free, unranked = [], [], []

    for r in subs:
        cost = fnum(r[COL["cost"]])
        cpr = fnum(r[fields["cpr"]])
        requests = fnum(r[fields["req"]])
        tokens = fnum(r[fields["tok"]])

        row = {
            "Solution": r[COL["solution"]],
            "Provider": provider_label_of_row(r),
            "Monthly Cost ($)": cost,
            "Estimate": r[COL["estimate"]],
            "Quota Basis": r[COL["basis"]],
            "Monthly Requests": requests,
            "Cost per Request ($)": cpr,
            "Monthly Tokens": tokens,
            "Notes": short_notes(r[COL["notes"]]),
        }

        if cost == 0:
            free.append(row)
        elif cpr is not None and cpr > 0:
            row["Requests per $"] = 1.0 / cpr
            row["Tokens per $"] = (tokens / cost) if tokens else None
            ranked.append(row)
        elif allow_published_fallback and r[COL["basis"]] == "published_request" \
                and fnum(r[COL["pub_cpr"]]) and fnum(r[COL["pub_cpr"]]) > 0:
            row["Requests per $"] = 1.0 / fnum(r[COL["pub_cpr"]])
            row["Tokens per $"] = None
            ranked.append(row)
        else:
            unranked.append(row)

    def row_value(row):
        return row["Tokens per $"] or row["Requests per $"] or 0

    def row_cost(row):
        return row["Monthly Cost ($)"] or 0

    def near_tie(better, rival):
        """True when the rival's weaker rate costs under VALUE_TIE_WASTE_USD a month.

        The better plan returns vh tokens per dollar and the rival vl. Buying the
        shortfall at the rival's own price costs cost * (1 - vl/vh) dollars a month,
        which is what the better rate is actually worth. Below the threshold the two
        plans are the same deal, so price decides.
        """
        vh, vl = row_value(better), row_value(rival)
        if not vh or not vl:
            return False
        return row_cost(rival) * (1.0 - vl / vh) < VALUE_TIE_WASTE_USD

    # Best value per dollar first, then by name for determinism.
    ranked.sort(key=lambda r: (-row_value(r), r["Solution"]))

    # Then let near-tied cheaper plans move up: when two neighbouring plans are within
    # VALUE_TIE_WASTE_USD a month of each other, the cheaper one is listed first. A fixed
    # sort key cannot express this because the tie window depends on the plan's price, so
    # this is a small bubble pass over ~100 rows. It is what lets Synthetic Go ($9)
    # represent the whole Go/Standard/Big rate instead of the $90 tier, DevPass Lite ($29)
    # represent Lite/Pro/Max, and BytePlus Lite ($10) beat BytePlus Pro ($50) on a tie.
    swapped = True
    while swapped:
        swapped = False
        for i in range(len(ranked) - 1):
            above, below = ranked[i], ranked[i + 1]
            if row_cost(below) < row_cost(above) and near_tie(above, below):
                ranked[i], ranked[i + 1] = below, above
                swapped = True

    free.sort(key=lambda r: -(r["Monthly Requests"] or 0))
    unranked.sort(key=lambda r: r["Monthly Cost ($)"])

    best_tokens = max((r["Tokens per $"] for r in ranked if r["Tokens per $"]), default=None)
    best_requests = max((r["Requests per $"] for r in ranked if r["Requests per $"]), default=None)

    # A provider's representative is the first row it appears in, which after the pass
    # above is the cheapest plan that shares its best near-tied rate.
    provider_best = {}
    for i, row in enumerate(ranked, 1):
        provider_best.setdefault(row["Provider"], i)

    def base_row(row, solution_suffix=""):
        tokens_per_dollar = row.get("Tokens per $")
        requests_per_dollar = row.get("Requests per $")
        value = tokens_per_dollar or requests_per_dollar
        return {
            "Solution": row["Solution"] + solution_suffix,
            "Monthly Cost ($)": f"{row['Monthly Cost ($)']:.2f}",
            "Value Metric": (
                f"{metric_label_prefix}tokens per $" if tokens_per_dollar
                else f"{metric_label_prefix}requests per $" if requests_per_dollar
                else ""
            ),
            "Value per $": (
                f"{tokens_per_dollar:,.0f}" if tokens_per_dollar
                else f"{requests_per_dollar:,.1f}" if requests_per_dollar
                else ""
            ),
            "Value vs Best (x)": (
                f"{tokens_per_dollar / best_tokens:.2f}" if tokens_per_dollar and best_tokens
                else f"{requests_per_dollar / best_requests:.2f}" if requests_per_dollar and best_requests
                else ""
            ),
            "Best Deal for Provider": "",
        }

    out = []
    for i, row in enumerate(ranked, 1):
        out_row = base_row(row)
        out_row["Rank"] = i
        out_row["Best Deal for Provider"] = "yes" if provider_best[row["Provider"]] == i else ""
        ordered = {"Rank": out_row.pop("Rank")}
        ordered.update(out_row)
        out.append(ordered)

    for row in free:
        out.append(base_row(row, " [free]"))
    for row in unranked:
        out.append(base_row(row, " [not rankable]"))

    # Rows are listed cheapest first; Rank stays the value-per-dollar rank.
    out.sort(key=lambda r: float(r["Monthly Cost ($)"]))

    header = [
        "Rank", "Solution", "Monthly Cost ($)", "Value Metric",
        "Value per $", "Value vs Best (x)", "Best Deal for Provider",
    ]
    path = write_report(outfile, header, out)
    return path, len(ranked), len(free), len(unranked)


def model_value_ranking(rows, outfile):
    """Report: every offering for every model a subscription carries.

    One row per (model, subscription plan) and per (model, API endpoint), so
    the cheapest way to run a model is visible at a glance. Models with a
    single offering stay in: a lone subscription is still the cheapest way to
    run that model. OpenRouter API rows expand into every endpoint that sells
    the model (data from openrouter_endpoints_cache.json).
    """
    plans = catalog.plan_catalog()
    endpoints_by_openrouter_id = load_openrouter_endpoints()

    names = {}
    for plan in plans:
        for model_id, name in zip(plan["model_ids"], plan["models"]):
            names.setdefault(model_id, name)
    for model in catalog.models():
        names.setdefault(model["id"], model["name"])

    rows_by_plan_model = {}
    rows_by_plan = {}
    for r in rows:
        if r[COL["type"]] != "Subscription":
            continue
        plan_id = r.get("Plan ID", "")
        model_id = r.get(COL["model_id"], "").strip()
        if not plan_id:
            continue
        if model_id:
            rows_by_plan_model[(plan_id, model_id)] = r
            names.setdefault(model_id, r[COL["model"]] or model_id)
        else:
            rows_by_plan.setdefault(plan_id, r)

    plans_by_model = {}
    for plan in plans:
        model_ids = set(plan["model_ids"]) | {
            mid for (plan_id, mid) in rows_by_plan_model if plan_id == plan["id"]}
        for model_id in model_ids:
            plans_by_model.setdefault(model_id, []).append(plan)

    openrouter_rows = {}
    other_api_rows = []
    for r in rows:
        if r[COL["type"]] != "API":
            continue
        if r[COL["provider_id"]] == "openrouter":
            # not every tracked model carries its OpenRouter id, so fall back
            # to the normalized name for the model <-> endpoint match
            key = catalog.norm(r[COL["model_id"]].strip() or r[COL["model"]])
            openrouter_rows.setdefault(key, []).append(r)
        else:
            other_api_rows.append(r)

    groups = []
    for model_id in plans_by_model:
        model_name = names.get(model_id, model_id)
        offerings = []

        for plan in plans_by_model[model_id]:
            row = (rows_by_plan_model.get((plan["id"], model_id))
                   or rows_by_plan.get(plan["id"]))
            cpr = None
            if row:
                cpr = fnum(row[COL["b_cpr"]]) or fnum(row[COL["pub_cpr"]])
            offerings.append({
                "Type": "Subscription",
                "Offering": row[COL["solution"]] if row else plan["name"],
                "Monthly": plan["cost"],
                "CPR": cpr,
            })

        for r in openrouter_rows.get(catalog.norm(model_id), []):
            endpoints = endpoints_by_openrouter_id.get(r[COL["model"]]) or []
            if not endpoints:
                cpr = fnum(r[COL["pub_cpr"]])
                if cpr:
                    offerings.append({"Type": "API", "Offering": r[COL["solution"]],
                                      "Monthly": None, "CPR": cpr})
                continue
            providers = [e.get("provider") for e in endpoints]
            for endpoint in endpoints:
                cpr = endpoint_cost_per_request(endpoint)
                if not cpr or cpr <= 0:
                    continue
                offerings.append({
                    "Type": "API",
                    "Offering": endpoint_offering_name(
                        model_name, endpoint,
                        providers.count(endpoint.get("provider")) > 1),
                    "Monthly": None,
                    "CPR": cpr,
                })

        for r in other_api_rows:
            if catalog.norm(r[COL["model_id"]].strip()) != catalog.norm(model_id):
                continue
            cpr = fnum(r[COL["pub_cpr"]])
            if cpr:
                offerings.append({"Type": "API", "Offering": r[COL["solution"]],
                                  "Monthly": None, "CPR": cpr})

        offerings.sort(key=lambda o: (o["CPR"] is None, o["CPR"] or 0,
                                      o["Offering"]))
        groups.append((model_name, offerings))

    ranked_rows = []
    for model_name, offerings in groups:
        for i, offering in enumerate(offerings, 1):
            cpr = offering["CPR"]
            monthly = offering["Monthly"]
            price = cpr if cpr is not None else (
                monthly if monthly is not None else float("inf"))
            ranked_rows.append((
                (cpr is None, price, model_name.lower(), offering["Offering"]),
                {
                    "Model": model_name,
                    "Rank in Model": i,
                    "Type": offering["Type"],
                    "Offering": offering["Offering"],
                    "Monthly Cost ($)": (f"{monthly:.2f}"
                                         if monthly is not None else ""),
                    "Cost per Request ($)": (f"{cpr:.6f}"
                                             if cpr is not None else ""),
                    "Best for Model": "yes" if i == 1 else "",
                }))

    # Every row is listed cheapest first by cost per request; rows without a
    # per-request price follow, ordered by monthly cost. Rank in Model still
    # says where the offering sits inside its own model.
    ranked_rows.sort(key=lambda pair: pair[0])
    out = [row for _key, row in ranked_rows]

    header = [
        "Model", "Rank in Model", "Type", "Offering",
        "Monthly Cost ($)", "Cost per Request ($)", "Best for Model",
    ]
    models = len({r["Model"] for r in out})
    path = write_report(outfile, header, out)
    return path, len(out), models


def break_even_report(rows, model_groups, outfile):
    """Report: at what monthly usage does a subscription beat paying API?

    Reference is the cheapest API offering of the same model.
    """
    out = []
    for r in rows:
        if r[COL["type"]] != "Subscription":
            continue
        cost = fnum(r[COL["cost"]])
        cpr = fnum(r[COL["b_cpr"]])
        n_plan = fnum(r[COL["b_req"]])
        if not cost or not cpr or cpr <= 0 or not n_plan:
            continue

        row = {
            "Solution": r[COL["solution"]],
            "Monthly Cost ($)": cost,
            "Plan Capacity (Benchmark Requests/mo)": n_plan,
            "Break-even Requests vs Same-model API": None,
            "Beats Same-model API at Full Capacity": "",
        }

        # same-model API comparison via normalized model groups
        key = sub_model_key(r, {k for k in model_groups})
        if key and key in model_groups:
            api_cprs = [
                fnum(ar[COL["pub_cpr"]])
                for ar in model_groups[key]
                if ar[COL["type"]] == "API"
                and fnum(ar[COL["pub_cpr"]]) and fnum(ar[COL["pub_cpr"]]) > 0
            ]
            if api_cprs:
                break_even = cost / min(api_cprs)
                row["Break-even Requests vs Same-model API"] = break_even
                row["Beats Same-model API at Full Capacity"] = (
                    "yes" if n_plan > break_even else "no")

        out.append(row)

    out.sort(key=lambda r: (
        (0, r["Break-even Requests vs Same-model API"], -r["Plan Capacity (Benchmark Requests/mo)"])
        if r["Break-even Requests vs Same-model API"] is not None
        else (1, 0, -r["Plan Capacity (Benchmark Requests/mo)"])
    ))

    header = ["Solution", "Monthly Cost ($)",
              "Plan Capacity (Benchmark Requests/mo)",
              "Break-even Requests vs Same-model API",
              "Beats Same-model API at Full Capacity"]

    out_rows = []
    for row in out:
        break_even = row["Break-even Requests vs Same-model API"]
        out_rows.append({
            "Solution": row["Solution"],
            "Monthly Cost ($)": f"{row['Monthly Cost ($)']:.2f}",
            "Plan Capacity (Benchmark Requests/mo)": f"{row['Plan Capacity (Benchmark Requests/mo)']:,.0f}",
            "Break-even Requests vs Same-model API": f"{break_even:,.0f}" if break_even else "",
            "Beats Same-model API at Full Capacity": row["Beats Same-model API at Full Capacity"],
        })
    # Rows are listed cheapest first; same-price rows keep break-even order.
    out_rows.sort(key=lambda r: float(r["Monthly Cost ($)"]))

    path = write_report(outfile, header, out_rows)
    return path, len(out_rows)


def budget_tiers_report(rows, outfile, tiers=None, top_n=3):
    """Report: best options at fixed monthly budget points."""
    if tiers is None:
        tiers = catalog.assumptions()["budget_tiers_usd"]
    subs = []
    for r in rows:
        if r[COL["type"]] != "Subscription":
            continue
        cost = fnum(r[COL["cost"]])
        cpr = fnum(r[COL["b_cpr"]])
        tokens = fnum(r[COL["b_tok"]])
        reqs = fnum(r[COL["b_req"]])
        if cost is None or (cost > 0 and (not cpr or cpr <= 0)):
            continue
        if tokens is None and reqs is None:
            continue
        # ranking value: prefer tokens, fall back to requests
        subs.append({"cost": cost, "tokens": tokens, "reqs": reqs,
                     "value": tokens if tokens is not None else reqs, "row": r})

    apis = []
    for r in rows:
        if r[COL["type"]] != "API":
            continue
        cpr = fnum(r[COL["pub_cpr"]])
        if cpr and cpr > 0:
            apis.append({"cpr": cpr, "row": r})

    out = []
    for tier in tiers:
        tier_subs = sorted((s for s in subs if s["cost"] <= tier),
                           key=lambda s: -s["value"])[:top_n]
        tier_apis = sorted(apis, key=lambda a: a["cpr"])[:top_n]
        tier_rows = []
        for s in tier_subs:
            r = s["row"]
            value = (s["tokens"] / s["cost"]) if s["tokens"] else (
                (s["reqs"] / s["cost"]) if s["reqs"] else None)
            tier_rows.append({
                "Budget ($)": tier,
                "Kind": "Subscription",
                "Solution": r[COL["solution"]],
                "Monthly Cost ($)": f"{s['cost']:.2f}",
                "Benchmark Monthly Tokens": f"{s['tokens']:,.0f}" if s["tokens"] is not None else "",
                "Value per $": f"{value:,.0f}" if value else "",
            })
        if tier != 0:
            for a in tier_apis:
                r = a["row"]
                capacity = tier / a["cpr"]
                tier_rows.append({
                    "Budget ($)": tier,
                    "Kind": "API (pay-per-use)",
                    "Solution": r[COL["solution"]],
                    "Monthly Cost ($)": f"{tier:.2f}",
                    "Benchmark Monthly Tokens": f"{capacity * BENCH_TOKENS_PER_REQUEST:,.0f}",
                    "Value per $": f"{BENCH_TOKENS_PER_REQUEST / a['cpr']:,.0f}",
                })
        # Within a budget tier, list the cheapest rows first.
        tier_rows.sort(key=lambda r: float(r["Monthly Cost ($)"]))
        out.extend(tier_rows)

    header = ["Budget ($)", "Kind", "Solution", "Monthly Cost ($)",
              "Benchmark Monthly Tokens", "Value per $"]
    path = write_report(outfile, header, out)
    return path, len(out)


def best_case_ranking(rows, outfile):
    """Report: best-case pricing — API with 100% cache hits vs subscriptions.

    Subscriptions have fixed quotas, so their benchmark value is already
    their best case. API rows are re-priced with every input token served
    from cache (published cache-read price where available, otherwise the
    calculator's 0.5x-prompt fallback). This is where cheap-cache providers
    like DeepSeek shine.
    """
    cache_pricing = {}
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, encoding="utf-8") as f:
            for m in json.load(f):
                cache_pricing[m.get("id", "")] = m.get("pricing", {})

    # DeepSeek Direct rows use hand-maintained prices from data/plans.json;
    # every other API row is priced by the OpenRouter cache.
    out = []
    for r in rows:
        if r[COL["type"]] == "Subscription":
            cost = fnum(r[COL["cost"]])
            cpr = fnum(r[COL["b_cpr"]]) or fnum(r[COL["pub_cpr"]])
            tokens = fnum(r[COL["b_tok"]])
            if not cost or not cpr or cpr <= 0:
                continue
            out.append({
                "Type": "Subscription",
                "Solution": r[COL["solution"]],
                "Best-case Cost per Request ($)": f"{cpr:.6f}",
                "Best-case vs 85% Benchmark (x)": "",
                "_sort": (tokens / cost) if tokens else (BENCH_TOKENS_PER_REQUEST / cpr),
            })
            continue

        model = r[COL["model"]].strip()
        pricing = None
        offer = catalog.api_offer(r[COL["solution"]])
        if offer:
            published = offer["prices_per_million"]
            pricing = {"prompt": published["input"] / 1e6,
                       "completion": published["output"] / 1e6,
                       "cached": published["cached_input"] / 1e6}
        elif model in cache_pricing:
            p = cache_pricing[model]
            try:
                prompt = float(p.get("prompt", 0) or 0)
                completion = float(p.get("completion", 0) or 0)
            except ValueError:
                continue
            if prompt <= 0 or completion <= 0:
                continue
            cached_raw = p.get("input_cache_read")
            cached = float(cached_raw) if cached_raw else prompt * 0.5
            pricing = {"prompt": prompt, "completion": completion, "cached": cached}
        else:
            continue

        best_cpr = BENCH_INPUT_TOKENS * pricing["cached"] + BENCH_OUTPUT_TOKENS * pricing["completion"]
        if best_cpr <= 0:
            continue
        bench_cpr = fnum(r[COL["pub_cpr"]])
        improvement = (bench_cpr / best_cpr) if bench_cpr and bench_cpr > 0 else None
        out.append({
            "Type": "API",
            "Solution": r[COL["solution"]],
            "Best-case Cost per Request ($)": f"{best_cpr:.6f}",
            "Best-case vs 85% Benchmark (x)": f"{improvement:.2f}" if improvement else "",
            "_sort": BENCH_TOKENS_PER_REQUEST / best_cpr,
        })

    out.sort(key=lambda r: -r["_sort"])
    for i, row in enumerate(out, 1):
        row["Rank"] = i
        del row["_sort"]
    header = ["Rank", "Type", "Solution",
              "Best-case Cost per Request ($)", "Best-case vs 85% Benchmark (x)"]
    path = write_report(outfile, header, out)
    return path, len(out)


def rate_limit_bottlenecks_report(rows, outfile):
    """Report: which quota (5h / weekly / monthly / daily) actually binds?

    Also derives a sustained working-day pace from each limit and takes the
    minimum, since any single constraint can bind on a given day.
    """
    out = []
    for r in rows:
        if r[COL["type"]] != "Subscription":
            continue
        lim5, limw, limm, limd = (fnum(r[COL["lim_5h"]]), fnum(r[COL["lim_wk"]]),
                                  fnum(r[COL["lim_mo"]]), fnum(r[COL["lim_dy"]]))
        cap5, capw, capm, capd = (fnum(r[COL["cap_5h"]]), fnum(r[COL["cap_wk"]]),
                                  fnum(r[COL["cap_mo"]]), fnum(r[COL["cap_dy"]]))
        caps = {"5-hour": cap5, "Weekly": capw, "Monthly": capm, "Daily": capd}
        present = {k: v for k, v in caps.items() if v and v > 0}
        if not present:
            continue
        binding = min(present, key=present.get)
        # sustained daily pace implied by each limit (any of them can bind a day)
        paces = {}
        if lim5:
            paces["5-hour"] = lim5 * HOURS_PER_WORKDAY / 5
        if limw:
            paces["Weekly"] = limw / DAYS_PER_WEEK
        if limm:
            paces["Monthly"] = limm / WORKING_DAYS_PER_MONTH
        if limd:
            paces["Daily"] = limd
        sustained = min(paces.values()) if paces else None
        out.append({
            "Solution": r[COL["solution"]],
            "Monthly Cost ($)": f"{fnum(r[COL['cost']]):.2f}",
            "Binding Limit (monthly capacity)": binding,
            "Binding Monthly Capacity": f"{present[binding]:,.0f}",
            "Sustained Requests per Workday": f"{sustained:,.1f}" if sustained else "",
        })

    # Cheapest first; same-price rows keep the sustained-pace order.
    out.sort(key=lambda r: (float(r["Monthly Cost ($)"]),
                            -float(r["Sustained Requests per Workday"].replace(",", "") or 0)))
    header = ["Solution", "Monthly Cost ($)",
              "Binding Limit (monthly capacity)", "Binding Monthly Capacity",
              "Sustained Requests per Workday"]
    path = write_report(outfile, header, out)
    return path, len(out)


# --- Coding benchmark data -------------------------------------------------
#
# data/models.json holds measured coding scores per model with an evidence
# grade; data/plans.json holds each plan's model lineup. Sources and retrieval
# dates:
# docs/research/coding-model-benchmarks.md. Update that doc first, then the
# data files, then rerun `make reports`.
#
# Evidence grades:
#   A - multi-board independent index (Vibe Coding Index, Dec 2026) or the
#       official SWE-bench Verified board
#   B - single independent or maker-published coding board
#   C - lineage estimate from an adjacent measured model (always marked)
#   D - no coding benchmark found (listed so the gap is visible, not hidden)
#
# Tier thresholds on the primary score (coding_index, else swe_verified, else
# terminal_bench):
#   frontier: index >= 74, or SWE-bench Verified >= 95, or Terminal-Bench >= 60
#   strong:   index >= 63, or SWE-bench Verified >= 85
#   capable:  index >= 50, or SWE-bench Verified >= 75
#   budget:   any measured score below that
BENCH_FILE = os.path.join(DATA_DIR, "models.json")

_TIERS = catalog.assumptions()["coding_tiers"]


def _tier_threshold(tier_name):
    """(coding_index, swe_verified, terminal_bench) floors for one tier."""
    tier = _TIERS[tier_name]
    return (tier["coding_index"], tier["swe_verified"],
            tier["terminal_bench"] or 0)


TIER_FRONTIER = _tier_threshold("frontier")
TIER_STRONG = _tier_threshold("strong")
TIER_CAPABLE = _tier_threshold("capable")

# Flash/value tier: a model qualifies only when "flash" is in its name
# (data/assumptions.json -> flash_model.name_contains).
_FLASH = catalog.assumptions()["flash_model"]
FLASH_NAME_SUBSTRING = _FLASH["name_contains"]

# Monthly budget cap for the coding reports. Inclusive: a plan that costs
# exactly BUDGET_CAP is in scope (the reports describe "sub-$51" plans).
BUDGET_CAP = catalog.assumptions()["budget_cap_usd"]


def load_model_benchmarks():
    """Coding benchmark rows from data/models.json, keyed by model name."""
    bench = catalog.benchmark_rows()
    return bench, catalog.benchmark_by_key()


def load_plan_catalog():
    """Plans with resolved lineups, straight from data/plans.json."""
    return catalog.plan_catalog()


def bench_primary_score(b):
    """The score a model ranks on: index, else SWE-bench, else Terminal-Bench."""
    for k in ("coding_index", "swe_verified", "terminal_bench"):
        v = fnum(b.get(k))
        if v:
            return v
    return None


def model_tier(b):
    """frontier / strong / capable / budget / unranked, per the thresholds."""
    idx = fnum(b.get("coding_index")) or 0
    swe = fnum(b.get("swe_verified")) or 0
    tb = fnum(b.get("terminal_bench")) or 0
    if idx >= TIER_FRONTIER[0] or swe >= TIER_FRONTIER[1] or tb >= TIER_FRONTIER[2]:
        return "frontier"
    if idx >= TIER_STRONG[0] or swe >= TIER_STRONG[1]:
        return "strong"
    if idx >= TIER_CAPABLE[0] or swe >= TIER_CAPABLE[1]:
        return "capable"
    if idx or swe or tb:
        return "budget"
    return "unranked"


def is_flash_model(b):
    """True only when "flash" appears in the model's name.

    Nothing else qualifies: cheap output plus a good score is a cheap good
    model, not a flash model. The name check is case-insensitive and covers
    "flash", "Flash" and "FLASH" but not e.g. "hydra" or "flatfish".
    """
    name = (b.get("model") or "")
    return FLASH_NAME_SUBSTRING in name.lower()


def collect_plan_models(rows, bench_by_key, plans=None, budget_cap=BUDGET_CAP):
    """Every plan within budget_cap -> its models with benchmark rows.

    The plan's lineup comes from data/plans.json; a model's monthly capacity
    comes from the master-CSV row that names it, else from the plan's own
    published figure (a shared credit allowance).
    """
    plans = plans if plans is not None else load_plan_catalog()
    per_model = {}
    per_plan = {}
    for r in rows:
        if r[COL["type"]] != "Subscription":
            continue
        plan_id = r.get(COL["plan_id"], "")
        capacity = fnum(r[COL["b_req"]])
        model_id = r.get(COL["model_id"], "")
        if plan_id and model_id and capacity:
            per_model[(plan_id, model_id)] = capacity
        if plan_id and capacity:
            per_plan[plan_id] = max(per_plan.get(plan_id, 0.0), capacity)

    by_plan = {}
    for plan in plans:
        if plan["cost"] is None or plan["cost"] > budget_cap or not plan["models"]:
            continue
        entry = by_plan.setdefault(plan["name"], {
            "cost": plan["cost"], "id": plan["id"],
            "provider": plan["provider"], "models": []})
        row_models = set(plan["row_model_ids"])
        for model_id, name in zip(plan["model_ids"], plan["models"]):
            bench = bench_by_key.get(norm_model(name))
            capacity = ""
            model_capacity = per_model.get((plan["id"], model_id))
            if model_capacity:
                capacity = f"{model_capacity:,.0f}/mo"
            elif model_id not in row_models and per_plan.get(plan["id"]):
                # shared credit/token allowance, not this model's own quota
                capacity = f"shared plan capacity {per_plan[plan['id']]:,.0f}/mo"
            record = {"name": name, "bench": bench}
            if bench is None:
                record["unmatched"] = True
            if capacity:
                record["capacity"] = capacity
            entry["models"].append(record)
    return by_plan


def score_cell(value):
    """A benchmark score cell: one decimal, or blank when unmeasured."""
    return "" if value is None else f"{value:.1f}"


def price_cell(value):
    """A dollar cell: two decimals, or blank when the price is unpublished."""
    return "" if value is None else f"{value:.2f}"


def model_coding_leaderboard_report(by_plan, bench_by_key, plans, outfile):
    """Report: every model on every sub-$51 subscription, with coding evidence.

    Ranked by evidence grade (A before B before C before D), then by primary
    score. Models with no coding benchmark stay visible as evidence D instead
    of being dropped. Plans whose lineups are not itemized appear as D rows
    named after the plan. Unmatched master-CSV models are printed to stdout as
    a refresh TODO.
    """
    out_rows = []
    for plan, info in by_plan.items():
        for entry in info["models"]:
            b = entry["bench"]
            if b is None:
                continue
            offers = ""
            for other, oinfo in by_plan.items():
                caps = [m.get("capacity", "") for m in oinfo["models"]
                        if norm_model(m["name"]) == norm_model(entry["name"])]
                if caps:
                    offers += ("; " if offers else "") + other + \
                        (f" ({caps[0]})" if caps[0] else "")
            out_rows.append({
                "Model": b["model"],
                "Tier": model_tier(b),
                "Coding Index": score_cell(b["coding_index"]),
                "SWE-bench Verified (%)": score_cell(b["swe_verified"]),
                "Terminal-Bench 4 (%)": score_cell(b["terminal_bench"]),
                "Evidence": b["evidence"],
                "Output $/Mtok": price_cell(b["output_price"]),
                "Cost per Solved Task ($)": price_cell(b["cost_per_solved"]),
                "Offered On (sub-$51 plans)": offers,
                "Basis / Notes": b["basis"] + ("; " + b["notes"] if b["notes"] else ""),
            })

    # plans whose lineups are not itemized: keep the gap visible
    for plan in plans:
        if plan["models"] or plan["cost"] is None or plan["cost"] > BUDGET_CAP:
            continue
        out_rows.append({
            "Model": plan["name"] + " (lineup not itemized)",
            "Tier": "unranked", "Coding Index": "", "SWE-bench Verified (%)": "",
            "Terminal-Bench 4 (%)": "", "Evidence": "D", "Output $/Mtok": "",
            "Cost per Solved Task ($)": "",
            "Offered On (sub-$51 plans)": plan["name"],
            "Basis / Notes": plan["lineup_basis"] or plan["notes"],
        })

    # merge duplicate per-plan rows into one row per model, deduping offers
    merged = {}
    for r in out_rows:
        key = norm_model(r["Model"])
        offers = r["Offered On (sub-$51 plans)"]
        parts = [p.strip() for p in offers.split("; ") if p.strip()]
        if key in merged:
            have = {p for p in merged[key]["Offered On (sub-$51 plans)"].split("; ") if p}
            new = [p for p in parts if p not in have]
            if new:
                joined = merged[key]["Offered On (sub-$51 plans)"]
                merged[key]["Offered On (sub-$51 plans)"] = (
                    (joined + "; " if joined else "") + "; ".join(new))
        else:
            r["Offered On (sub-$51 plans)"] = "; ".join(parts)
            merged[key] = r
    out_rows = list(merged.values())
    ev_order = {"A": 0, "B": 1, "C": 2, "D": 3, "": 4}
    out_rows.sort(key=lambda r: (
        ev_order.get(r["Evidence"], 4),
        -(bench_primary_score(r) or 0),
        r["Model"].lower(),
    ))

    header = ["Rank", "Model", "Tier", "Coding Index", "SWE-bench Verified (%)",
              "Terminal-Bench 4 (%)", "Evidence", "Output $/Mtok",
              "Cost per Solved Task ($)", "Offered On (sub-$51 plans)",
              "Basis / Notes"]
    out = []
    for i, r in enumerate(out_rows, 1):
        row = {"Rank": i}
        row.update(r)
        out.append(row)

    # refresh TODO: master-CSV models with no benchmark row
    unmatched = sorted({m["name"] for info in by_plan.values()
                        for m in info["models"] if m.get("unmatched")})
    if unmatched:
        print(f"NOTE: {len(unmatched)} subscription models lack benchmark rows "
              f"in {os.path.basename(BENCH_FILE)} - add them on the next "
              "benchmark refresh:")
        for name in unmatched:
            print(f"      - {name}")

    path = write_report(outfile, header, out)
    return path, len(out)


def coding_picks_report(by_plan, outfile, rates=None):
    """Report: two coding plan suggestions within $50/month, computed.

    Flash plan      - plans ranked by coverage of flash/value models (cheap
                      output + elite measured coding score; is_flash_model).
    Strongest plan  - plans ranked by coverage of frontier-tier models
                      (model_tier == frontier), tie-broken by summed primary
                      score, then price.
    Combo within budget - the strongest plan stacked with quantified frontier
                      overflow, and the flash leader stacked likewise.

    Every number comes from data/models.json, the master CSV
    capacities, or arithmetic on them; nothing is hand-listed per model.
    """

    def models_cell(entries, fmt):
        parts = []
        for m in entries:
            b = m["bench"]
            parts.append(fmt(m, b))
        return "; ".join(parts)

    def fmt_flash(m, b):
        score = f"index {b['coding_index']}" if b["coding_index"] else (
            f"Terminal-Bench {b['terminal_bench']}%" if b["terminal_bench"] else "no index")
        s = f"{b['model']} ({score}"
        if b["swe_verified"]:
            s += f", SWE {b['swe_verified']}%"
        s += ")"
        if m.get("capacity"):
            s += f": {m['capacity']}"
        return s

    def fmt_frontier(m, b):
        return fmt_flash(m, b)

    def capacity_number(cap):
        m = re.match(r"([\d,]+)/mo", cap or "")
        return float(m.group(1).replace(",", "")) if m else 0.0

    def plan_capacity(models):
        """Total capacity a plan's models represent.

        Credit-metered plans (Charm, Kimi) share one plan-level capacity
        across models; summing per-model values would double-count it, so
        equal capacities count once. Per-model-quota plans (OpenCode,
        Synthetic, ChatGPT Plus) have distinct values and sum normally.
        """
        vals = {capacity_number(m.get("capacity", "")) for m in models}
        return sum(v for v in vals if v)

    plans = [(plan, info) for plan, info in by_plan.items()
             if info["cost"] is not None and info["cost"] <= BUDGET_CAP]

    flash_plans = []
    for plan, info in plans:
        flash = [m for m in info["models"] if m["bench"] and is_flash_model(m["bench"])]
        if flash:
            flash_plans.append((plan, info, flash))
    flash_plans.sort(key=lambda p: (
        -plan_capacity(p[2]),
        p[1]["cost"], p[0]))

    frontier_plans = []
    for plan, info in plans:
        frontier = [m for m in info["models"]
                    if m["bench"] and model_tier(m["bench"]) == "frontier"]
        if frontier:
            frontier_plans.append((plan, info, frontier))
    frontier_plans.sort(key=lambda p: (
        -sum(bench_primary_score(m["bench"]) or 0 for m in p[2]),
        -len(p[2]), p[1]["cost"], -plan_capacity(p[2]), p[0]))
    out = []

    def tier_note(plan):
        """Say so when a cheaper tier of this provider buys the same at a better rate."""
        r = (rates or {}).get(plan)
        if not r or not r.get("ratio") or r["ratio"] >= 0.98 or not r.get("best_plan"):
            return ""
        return (f"; tier check: {r['best_plan']} offers the same lineup at a "
                f"better rate ({1 / r['ratio']:.2f}x cheaper per request)")

    def add(section, pick, plan, cost, models, capacity, caveat):
        caveat = caveat + tier_note(plan)
        out.append({
            "Section": section, "Pick": str(pick), "Solution": plan,
            "Monthly Cost ($)": f"${cost:,.0f}",
            "Models and Benchmark Evidence": models,
            "Monthly Capacity (master CSV)": capacity,
            "Caveat / Notes": caveat,
        })

    for i, (plan, info, flash) in enumerate(flash_plans[:4], 1):
        caps = [m.get("capacity", "") for m in flash]
        add("Flash plan - best flash coding models", i, plan, info["cost"],
            models_cell(flash, fmt_flash),
            "; ".join(c for c in caps if c),
            "flash models only: models with \"flash\" in the name")

    for i, (plan, info, frontier) in enumerate(frontier_plans[:8], 1):
        add("Strongest plan - strongest coding models", i, plan, info["cost"],
            models_cell(frontier, fmt_frontier),
            "; ".join(m.get("capacity", "") for m in frontier
                       if m.get("capacity")),
            "frontier tier: coding index >= "
            f"{TIER_FRONTIER[0]}, or SWE-bench Verified >= {TIER_FRONTIER[1]}%, "
            f"or Terminal-Bench >= {TIER_FRONTIER[2]}%")

    # combos: strongest leader + frontier overflow, and flash leader + the
    # same; both must stay within BUDGET_CAP (inclusive)
    if frontier_plans and flash_plans:
        def best_overflow(exclude, budget_with):
            """Highest-scored frontier plan with quantified capacity that fits."""
            cands = [p for p in frontier_plans
                     if p[0] not in exclude
                     and any(m.get("capacity") for m in p[2])
                     and budget_with + p[1]["cost"] <= BUDGET_CAP]
            return cands[0] if cands else None

        best_strongest = frontier_plans[0]
        overflow = best_overflow({best_strongest[0]}, best_strongest[1]["cost"])
        if overflow:
            combo_models = [m["bench"]["model"] for m in overflow[2]
                            if m.get("capacity")]
            add("Combo within budget", 1,
                f"{best_strongest[0]} + {overflow[0]}",
                best_strongest[1]["cost"] + overflow[1]["cost"],
                f"{best_strongest[0]} frontier models plus quantified overflow "
                f"({', '.join(combo_models)})",
                "; ".join(f"{m['bench']['model']} {m.get('capacity', '')}"
                           for m in overflow[2] if m.get("capacity")),
                "strongest plan plus measured frontier overflow within budget")
        best_flash = flash_plans[0]
        overflow2 = best_overflow({best_flash[0]}, best_flash[1]["cost"])
        if overflow2:
            add("Combo within budget", 2,
                f"{best_flash[0]} + {overflow2[0]}",
                best_flash[1]["cost"] + overflow2[1]["cost"],
                f"{best_flash[0]} flash capacity plus frontier overflow "
                f"({', '.join(m['bench']['model'] for m in overflow2[2])})",
                "; ".join(f"{m['bench']['model']} {m.get('capacity', '')}"
                           for m in overflow2[2] if m.get("capacity")),
                "maximum measured coding throughput within budget")
    header = ["Section", "Pick", "Solution", "Monthly Cost ($)",
              "Models and Benchmark Evidence",
              "Monthly Capacity (master CSV)", "Caveat / Notes"]
    path = write_report(outfile, header, out)
    return path, len(out)


def _plan_benchmark_capacity(rows, plan_id):
    """Benchmark requests/month for a plan: monthly estimate, else monthly quota.

    Prefers the credit/token-based benchmark estimate (b_req) because it is the
    honest monthly figure; falls back to a published monthly quota (BytePlus
    counts model invocations) and ignores 5-hour-derived effective capacity,
    which would overstate a month.
    """
    best = 0.0
    for r in rows:
        if r[COL["type"]] != "Subscription":
            continue
        if r.get(COL["plan_id"], "") != plan_id:
            continue
        for col in (COL["b_req"], COL["cap_mo"]):
            v = fnum(r[col])
            if v and v > best:
                best = v
    return best


def plan_value_rates(rows, by_plan):
    """Plan -> its benchmark requests/$ and the value-leader tier of its provider.

    Used by coding_plan_value.csv and by the picks report, so a plan suggestion
    can state whether a cheaper tier of the same provider buys the same catalog
    at a better rate.
    """
    groups = {}
    for plan, info in by_plan.items():
        cost = info["cost"]
        if cost is None or cost > BUDGET_CAP:
            continue
        if not any(m["bench"] is not None for m in info["models"]):
            continue  # unscored lineup: no rate to compute
        groups.setdefault(info["provider"], []).append(plan)

    rates = {}
    for provider, plans in groups.items():
        for plan in plans:
            cost = by_plan[plan]["cost"]
            capacity = _plan_benchmark_capacity(rows, by_plan[plan]["id"])
            rate = (capacity / cost) if (cost and capacity) else None
            rates[plan] = {"cost": cost, "capacity": capacity, "rate": rate,
                           "provider": provider}
        scored = [(p, rates[p]["rate"]) for p in plans if rates[p]["rate"]]
        if scored:
            best_plan, best_rate = max(scored, key=lambda pr: pr[1])
        else:
            best_plan, best_rate = None, None
        for plan in plans:
            r = rates[plan]
            r["best_plan"] = best_plan
            r["ratio"] = (r["rate"] / best_rate) if (r["rate"] and best_rate) else None
    return rates


def coding_plan_value_report(rows, by_plan, outfile):
    """Report: does buying the bigger tier of the same provider pay off?

    Groups plans that offer an identical model lineup (same provider, same
    catalog), computes benchmark requests per dollar for each, and marks the
    tier with the best rate. Bigger tiers that buy only more capacity at a
    worse rate - the usual case - are flagged, so a $50 tier cannot quietly
    look better than the $10 tier of the same catalog.

    Within a group the comparison is apples to apples (same models), so the
    rate difference is real. Across groups it is not comparable and the other
    value reports should be used.
    """
    # Group by provider: tiers of one provider are the natural comparison set.
    # When their lineups differ (a bigger tier adds models or context), the
    # verdict says so, because then the rate comparison is not purely overhead.
    groups = {}
    for plan, info in by_plan.items():
        cost = info["cost"]
        if cost is None or cost > BUDGET_CAP:
            continue
        names = tuple(sorted(norm_model(m["name"]) for m in info["models"]
                             if m["bench"] is not None))
        if not names:
            continue  # unscored lineup: nothing to rate
        groups.setdefault(info["provider"], []).append((plan, cost, info, names))

    def fmt_lineup(a, b):
        """Short description of how two lineups differ, or '' when identical."""
        if a == b:
            return ""
        only_a, only_b = set(a) - set(b), set(b) - set(a)
        if not only_a and not only_b:
            return ""
        return "different lineup"

    out = []
    for provider, plan_info in groups.items():
        rated = []
        for plan, cost, info, names in plan_info:
            capacity = _plan_benchmark_capacity(rows, info["id"])
            rate = (capacity / cost) if (cost and capacity) else None
            rated.append({"plan": plan, "cost": cost, "capacity": capacity,
                          "rate": rate, "names": names})
        scored = [r for r in rated if r["rate"]]
        best = max(scored, key=lambda r: r["rate"]) if scored else None
        cheapest = min(scored, key=lambda r: r["cost"]) if scored else None

        for r in sorted(rated, key=lambda r: -(r["rate"] or 0)):
            ratio = (r["rate"] / best["rate"]) if (best and r["rate"]) else None
            note = fmt_lineup(best["names"], r["names"]) if best else ""
            if best and r["plan"] == best["plan"]:
                verdict = ("Best value tier" if len(scored) > 1
                           else "Only quantified tier")
            elif ratio is None:
                verdict = "Rate not published"
            elif ratio >= 0.98 and cheapest and r["plan"] == cheapest["plan"]:
                verdict = "Tied rate and cheapest: buy this"
            elif ratio >= 0.98:
                verdict = "Same rate, more capacity"
            else:
                verdict = (f"Worse rate: {1 / ratio:.2f}x the price per request "
                           f"of {best['plan']}")
                if note:
                    verdict += f" ({note})"
            out.append({
                "Provider": provider,
                "Plan": r["plan"],
                "Monthly Cost ($)": f"{r['cost']:.2f}",
                "Benchmark Requests/mo": f"{r['capacity']:,.0f}" if r["capacity"] else "",
                "Requests per $": f"{r['rate']:,.1f}" if r["rate"] else "",
                "Value vs Best Tier (x)": f"{ratio:.2f}" if ratio else "",
                "Tier Verdict": verdict,
            })

    # Rows are listed cheapest first; same-price rows keep the provider order,
    # with the best rate first inside each provider group.
    out.sort(key=lambda r: float(r["Monthly Cost ($)"]))
    header = ["Provider", "Plan", "Monthly Cost ($)", "Benchmark Requests/mo",
              "Requests per $", "Value vs Best Tier (x)", "Tier Verdict"]
    path = write_report(outfile, header, out)
    return path, len(out)


def data_freshness_report(outfile, as_of=None):
    """Report: how old is each provider's data?

    Every provider carries the date its prices were last confirmed against the
    source page. This report compares that with the age limit in
    data/assumptions.json, so a stale provider is visible instead of implied by
    a price table that nobody re-checked.
    """
    as_of_date = as_of or date.today()
    limit = catalog.assumptions()["provider_stale_after_days"]
    plans_by_provider = {}
    for plan in catalog.plan_catalog():
        plans_by_provider.setdefault(plan["provider_id"], []).append(plan["name"])

    out = []
    for provider in catalog.providers():
        retrieved = provider.get("retrieved") or ""
        age = ""
        status = "no date"
        if retrieved:
            age_days = (as_of_date - date.fromisoformat(retrieved)).days
            age = age_days
            status = "stale" if age_days > limit else "current"
        out.append({
            "Provider": provider["label"],
            "Provider ID": provider["id"],
            "Plans": len(plans_by_provider.get(provider["id"], [])),
            "Last Confirmed": retrieved,
            "Age (days)": age if age != "" else "",
            "Status": status,
            "Source": provider["source"],
        })

    out.sort(key=lambda r: (-(r["Age (days)"] if r["Age (days)"] != "" else 10**6),
                            r["Provider"]))
    header = ["Provider", "Provider ID", "Plans", "Last Confirmed", "Age (days)",
              "Status", "Source"]
    path = write_report(outfile, header, out)
    stale = [r["Provider"] for r in out if r["Status"] == "stale"]
    return path, len(out), stale, limit


def write_report(name, header, rows):
    os.makedirs(REPORTS_DIR, exist_ok=True)
    path = os.path.join(REPORTS_DIR, name)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=header, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return path


def main():
    audit.report()
    rows = load_rows()

    bench_fields = {"req": COL["b_req"], "cpr": COL["b_cpr"], "tok": COL["b_tok"]}
    worst_fields = {"req": COL["w_req"], "cpr": COL["w_cpr"], "tok": COL["w_tok"]}

    path, n_rank, n_free, n_unranked = subscription_ranking(
        rows, bench_fields, "benchmark", True, "subscription_value_ranking.csv")
    print(f"{path}: {n_rank} ranked / {n_free} free / {n_unranked} not rankable")

    path, n_rank, n_free, n_unranked = subscription_ranking(
        rows, worst_fields, "worst-case", False, "subscription_worst_case_ranking.csv",
        metric_label_prefix="worst-case ")
    print(f"{path}: {n_rank} ranked / {n_free} free / {n_unranked} not rankable")

    # model groups reused by both the model ranking and the break-even report
    api_keys = {api_model_key(r) for r in rows if r[COL["type"]] == "API"}
    api_keys.discard(None)
    known_keys = set(api_keys)
    for r in rows:
        if r[COL["type"]] == "Subscription":
            key = sub_model_key(r, api_keys)
            if key:
                known_keys.add(key)
    model_groups = {}
    for r in rows:
        if r[COL["type"]] == "Subscription":
            key = sub_model_key(r, known_keys)
        else:
            key = api_model_key(r)
        if key:
            model_groups.setdefault(key, []).append(r)

    path, n_rows, n_models = model_value_ranking(rows, "model_value_ranking.csv")
    print(f"{path}: {n_rows} offering rows across {n_models} models")

    path, n_rows = break_even_report(rows, model_groups, "subscription_vs_api_break_even.csv")
    print(f"{path}: {n_rows} subscription rows")

    path, n_rows = budget_tiers_report(rows, "budget_tiers.csv")
    print(f"{path}: {n_rows} rows")

    path, n_rows = best_case_ranking(rows, "best_case_ranking.csv")
    print(f"{path}: {n_rows} rows")

    path, n_rows = rate_limit_bottlenecks_report(rows, "rate_limit_bottlenecks.csv")
    print(f"{path}: {n_rows} rows")

    # coding benchmark data drives the leaderboard and the two plan suggestions
    bench, bench_by_key = load_model_benchmarks()
    plans = load_plan_catalog()
    by_plan = collect_plan_models(rows, bench_by_key, plans)

    path, n_rows = model_coding_leaderboard_report(
        by_plan, bench_by_key, plans, "model_coding_leaderboard.csv")
    print(f"{path}: {n_rows} model rows")

    rates = plan_value_rates(rows, by_plan)

    path, n_rows = coding_picks_report(by_plan, "coding_subscription_picks.csv", rates)
    print(f"{path}: {n_rows} rows")

    path, n_rows = coding_plan_value_report(rows, by_plan, "coding_plan_value.csv")
    print(f"{path}: {n_rows} plan rows")

    path, n_rows, stale, limit = data_freshness_report("data_freshness.csv")
    print(f"{path}: {n_rows} providers, stale after {limit} days")
    if stale:
        print(f"STALE ({len(stale)}): " + ", ".join(stale))


if __name__ == "__main__":
    main()
