#!/usr/bin/env python
"""Derive small decision-support CSVs from subscription_vs_api_comparison.csv.

Each report is a small, self-contained CSV aimed at one common question.
Run:  python3 scripts/make_reports.py   (or: make reports)
"""

import csv
import json
import os
import re

# Inputs and outputs live at the repo root regardless of the caller's cwd.
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARENT_CSV = os.path.join(ROOT_DIR, "subscription_vs_api_comparison.csv")
CACHE_FILE = os.path.join(ROOT_DIR, "openrouter_cache.json")
REPORTS_DIR = os.path.join(ROOT_DIR, "reports")

# Same benchmark request profile as calculate.py: 60k input tokens at an 85%
# cache-hit rate plus 1k output tokens.
BENCH_INPUT_TOKENS = 60000
BENCH_OUTPUT_TOKENS = 1000
BENCH_CACHE_HIT_RATE = 0.85
BENCH_TOKENS_PER_REQUEST = BENCH_INPUT_TOKENS + BENCH_OUTPUT_TOKENS

# Working-month assumptions (mirrors calculate.py)
WORKING_DAYS_PER_MONTH = 22
HOURS_PER_WORKDAY = 8
DAYS_PER_WEEK = 5  # 22 working days / 4.4 working weeks

# Two neighbouring plans are treated as the same value when the better rate saves less
# than this many dollars a month at the cheaper plan's price:
#   waste = cheaper_cost * (1 - cheaper_value / better_value)
# So "returns 99.998% of the best rate, which at $9/month is 2 hundredths of a cent" is a
# tie and the cheaper plan is listed first, while a rate gap worth real money is not.
# Measuring the window in monthly dollars keeps it self-scaling: it absorbs rounding
# artifacts (Synthetic Go's 243,898,333 tokens/$ vs Standard's 243,902,400) and still
# separates rates that genuinely differ, which a fixed percentage window does not
# (a 33% window merges Synthetic with OpenCode Go, which really is 12% better per dollar).
VALUE_TIE_WASTE_USD = 0.50

COL = {
    "solution": "Solution",
    "type": "Type",
    "model": "Model",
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


PROVIDER_PREFIXES = [
    "GitHub Copilot", "Awan LLM", "Standard Compute", "Ollama Cloud",
    "Baidu Comate", "Charm Hyper", "StepFun", "OpenCode", "OpenRouter",
    "Synthetic", "Alibaba Cloud", "DevPass", "Neuralwatt", "routing.run",
]


def provider_of(name):
    for prefix in PROVIDER_PREFIXES:
        if name.startswith(prefix):
            return prefix
    return name.split(" ")[0]


def short_notes(notes, limit=110):
    notes = (notes or "").strip()
    if len(notes) <= limit:
        return notes
    return notes[: limit - 1].rstrip() + "\u2026"


def norm_model(name):
    """Normalize a model id/display name for grouping across sources."""
    s = name.strip()
    if "/" in s:
        s = s.split("/")[-1]
    s = re.sub(r":(batch|free)$", "", s, flags=re.IGNORECASE)
    # quantization/variant suffixes that would otherwise block matching
    s = re.sub(r"-(nvfp4|fp8|fp4|int8|awq|gptq)$", "", s, flags=re.IGNORECASE)
    return re.sub(r"[^a-z0-9]", "", s.lower())


def sub_model_key(row, known_keys):
    """Model grouping key for a subscription row, or None."""
    model = row[COL["model"]].strip()
    if not model:
        m = re.search(r"\(([^)]*)\)", row[COL["solution"]])
        if m:
            model = m.group(1).split(",")[0].strip()
            model = re.sub(r"\s+benchmark$", "", model, flags=re.IGNORECASE)
    if not model:
        return None
    key = norm_model(model)
    return key if key in known_keys else None


def api_model_key(row):
    model = row[COL["model"]].strip()
    if model.startswith("DeepSeek Direct:"):
        m = re.search(r"deepseek-v[\d.]+-[a-z0-9-]+", model, flags=re.IGNORECASE)
        if m:
            return norm_model(m.group(0))
        return None
    if not model:
        return None
    return norm_model(model)


def model_display_name(group):
    """Pick a readable group label: prefer a subscription display name."""
    sub_names = [r[COL["model"]].strip() for r in group
                 if r[COL["type"]] == "Subscription" and r[COL["model"]].strip()]
    if not sub_names:
        # subscriptions that carry the model only in the plan name, e.g.
        # "ChatGPT Pro $200 (GPT-5.6 Terra, 20x)"
        for r in group:
            if r[COL["type"]] != "Subscription":
                continue
            m = re.search(r"\(([^)]*)\)", r[COL["solution"]])
            if m:
                sub_names.append(m.group(1).split(",")[0].strip())
    if sub_names:
        return min(sub_names, key=len)
    api_names = [r[COL["model"]].strip() for r in group if r[COL["type"]] == "API"]
    return min(api_names, key=len) if api_names else "?"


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
            "Provider": provider_of(r[COL["solution"]]),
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

    header = [
        "Rank", "Solution", "Monthly Cost ($)", "Value Metric",
        "Value per $", "Value vs Best (x)", "Best Deal for Provider",
    ]
    path = write_report(outfile, header, out)
    return path, len(ranked), len(free), len(unranked)


def model_value_ranking(rows, outfile):
    """Report: for each model, which provider/plan offers the best value?

    Groups subscriptions and API rows by normalized model name and ranks the
    offerings inside each model by tokens-per-$ (API: 61k-token benchmark
    request price; subscriptions: their benchmark monthly tokens / cost).
    Only models with two or more offerings are included.
    """
    api_keys = {api_model_key(r) for r in rows if r[COL["type"]] == "API"}
    api_keys.discard(None)
    known_keys = set(api_keys)
    for r in rows:
        if r[COL["type"]] == "Subscription":
            key = sub_model_key(r, api_keys)
            if key:
                known_keys.add(key)

    groups = {}
    for r in rows:
        if r[COL["type"]] == "Subscription":
            key = sub_model_key(r, known_keys)
        else:
            key = api_model_key(r)
        if not key:
            continue
        groups.setdefault(key, []).append(r)

    out = []
    # groups ordered by their cheapest offering, offerings by cost per request
    def group_best_cpr(group):
        vals = [fnum(r[COL["pub_cpr"]]) for r in group
                if fnum(r[COL["pub_cpr"]]) and fnum(r[COL["pub_cpr"]]) > 0]
        return min(vals) if vals else float("inf")

    for key in sorted(groups, key=lambda k: (group_best_cpr(groups[k]), k)):
        group = groups[key]
        # decision-useful groups only: at least one subscription offering
        if not any(r[COL["type"]] == "Subscription" for r in group) or len(group) < 2:
            continue
        display = model_display_name(group)
        ranked_rows = []
        for r in group:
            if r[COL["type"]] == "Subscription":
                cost = fnum(r[COL["cost"]])
                cpr = fnum(r[COL["b_cpr"]]) or fnum(r[COL["pub_cpr"]])
                tokens = fnum(r[COL["b_tok"]])
                tps = (tokens / cost) if (cost and tokens) else (
                    (BENCH_TOKENS_PER_REQUEST / cpr) if cpr else None)
                ranked_rows.append({
                    "Provider": provider_of(r[COL["solution"]]),
                    "Type": "Subscription",
                    "Offering": r[COL["solution"]],
                    "Monthly Cost ($)": cost,
                    "Cost per Request ($)": cpr,
                    "Tokens per $": tps,
                })
            else:
                cpr = fnum(r[COL["pub_cpr"]])
                if not cpr or cpr <= 0:
                    continue
                ranked_rows.append({
                    "Provider": r[COL["model"]].split("/")[0] if "/" in r[COL["model"]] else "Direct",
                    "Type": "API",
                    "Offering": r[COL["solution"]],
                    "Monthly Cost ($)": None,
                    "Cost per Request ($)": cpr,
                    "Tokens per $": BENCH_TOKENS_PER_REQUEST / cpr,
                })

        ranked_rows.sort(key=lambda x: x["Cost per Request ($)"] or 0)
        for i, rr in enumerate(ranked_rows, 1):
            out.append({
                "Model": display,
                "Rank in Model": i,
                "Type": rr["Type"],
                "Offering": rr["Offering"],
                "Monthly Cost ($)": f"{rr['Monthly Cost ($)']:.2f}" if rr["Monthly Cost ($)"] is not None else "",
                "Cost per Request ($)": f"{rr['Cost per Request ($)']:.6f}" if rr["Cost per Request ($)"] else "",
                "Best for Model": "yes" if i == 1 else "",
            })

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

    path = write_report(outfile, header, out_rows)
    return path, len(out_rows)


def budget_tiers_report(rows, outfile, tiers=(0, 10, 20, 50, 100, 200), top_n=3):
    """Report: best options at fixed monthly budget points."""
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
        for s in tier_subs:
            r = s["row"]
            value = (s["tokens"] / s["cost"]) if s["tokens"] else (
                (s["reqs"] / s["cost"]) if s["reqs"] else None)
            out.append({
                "Budget ($)": tier,
                "Kind": "Subscription",
                "Solution": r[COL["solution"]],
                "Monthly Cost ($)": f"{s['cost']:.2f}",
                "Benchmark Monthly Tokens": f"{s['tokens']:,.0f}" if s["tokens"] is not None else "",
                "Value per $": f"{value:,.0f}" if value else "",
            })
        if tier == 0:
            continue
        for a in tier_apis:
            r = a["row"]
            capacity = tier / a["cpr"]
            out.append({
                "Budget ($)": tier,
                "Kind": "API (pay-per-use)",
                "Solution": r[COL["solution"]],
                "Monthly Cost ($)": f"{tier:.2f}",
                "Benchmark Monthly Tokens": f"{capacity * BENCH_TOKENS_PER_REQUEST:,.0f}",
                "Value per $": f"{BENCH_TOKENS_PER_REQUEST / a['cpr']:,.0f}",
            })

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

    # DeepSeek Direct rows use direct-API pricing not present in the cache.
    deepseek_direct = {
        "DeepSeek Direct: deepseek-v4-flash (off-peak)": (0.00000022, 0.00000066, 0.000000007),
        "DeepSeek Direct: deepseek-v4-flash (peak)": (0.00000044, 0.00000132, 0.000000014),
        "DeepSeek Direct: deepseek-v4-pro (off-peak)": (0.00000066, 0.00000198, 0.000000022),
        "DeepSeek Direct: deepseek-v4-pro (peak)": (0.00000132, 0.00000396, 0.000000044),
    }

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
        if model in deepseek_direct:
            prompt, completion, cached = deepseek_direct[model]
            pricing = {"prompt": prompt, "completion": completion, "cached": cached}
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

    out.sort(key=lambda r: -float(r["Sustained Requests per Workday"].replace(",", "") or 0))
    header = ["Solution", "Monthly Cost ($)",
              "Binding Limit (monthly capacity)", "Binding Monthly Capacity",
              "Sustained Requests per Workday"]
    path = write_report(outfile, header, out)
    return path, len(out)


def write_report(name, header, rows):
    os.makedirs(REPORTS_DIR, exist_ok=True)
    path = os.path.join(REPORTS_DIR, name)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=header, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return path


def main():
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


if __name__ == "__main__":
    main()
