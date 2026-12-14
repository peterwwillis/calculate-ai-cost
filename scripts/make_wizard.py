"""Export the subscription data as a JS payload for the picker wizard.

The wizard page (wizard/index.html) is static: it loads wizard/data.js, which
this script writes as `window.WIZARD_DATA = {...}`. A plain script assignment
rather than fetch() keeps the page working from file:// with no web server.

Every number here comes from the master CSV (subscription_vs_api_comparison.csv)
and the model evidence in data/. Nothing is re-derived or invented: a plan with
no published capacity keeps capacity=None and the page shows it as unranked
instead of guessing.
"""

import csv
import json
import os
import re

import catalog
from make_reports import (
    COL,
    BENCH_CACHE_HIT_RATE,
    BENCH_INPUT_TOKENS,
    BENCH_OUTPUT_TOKENS,
    DAYS_PER_WEEK,
    HOURS_PER_WORKDAY,
    TIER_CAPABLE,
    TIER_FRONTIER,
    TIER_STRONG,
    ROOT_DIR,
    WORKING_DAYS_PER_MONTH,
    bench_primary_score,
    fnum,
    is_flash_model,
    load_model_benchmarks,
    load_plan_family_models,
    load_rows,
    model_tier,
    norm_model,
    provider_of,
)

OUT_FILE = os.path.join(ROOT_DIR, "wizard", "data.js")
GENERATED_AGAINST = "subscription_vs_api_comparison.csv"

TIER_RANK = {"frontier": 4, "strong": 3, "capable": 2, "budget": 1, "unranked": 0}

# Ordered: first match wins. Keys match norm_model() output (lowercase alnum).
FAMILY_RULES = [
    (r"^claude", "claude", "Anthropic Claude"),
    (r"^copilot", "openai", "OpenAI GPT"),
    (r"^gpt", "openai", "OpenAI GPT"),
    (r"^gemma", "google", "Google"),
    (r"^gemini", "google", "Google"),
    (r"^grok", "xai", "xAI Grok"),
    (r"^kimi", "kimi", "Kimi"),
    (r"^glm", "glm", "Z.ai GLM"),
    (r"^deepseek", "deepseek", "DeepSeek"),
    (r"^qwen", "qwen", "Qwen"),
    (r"^minimax", "minimax", "MiniMax"),
    (r"^mimo", "mimo", "Xiaomi MiMo"),
    (r"^hy\d", "hunyuan", "Tencent Hunyuan"),
    (r"nemotron", "nvidia", "NVIDIA Nemotron"),
    (r"^llama", "llama", "Meta Llama"),
    (r"^step", "stepfun", "StepFun"),
    (r"^seed", "bytedance", "ByteDance Seed"),
    (r"^apertus", "apertus", "Apertus"),
    (r"^brick", "brick", "Brick"),
    (r"^mistral", "mistral", "Mistral"),
    (r"^longcat", "longcat", "Meituan LongCat"),
    (r"^muse", "meta", "Meta Muse"),
]

POOL_DESCRIPTOR = re.compile(r"(small|medium|large) models|credit", re.IGNORECASE)


def family_of(model_name):
    key = norm_model(model_name)
    for pattern, fam_id, label in FAMILY_RULES:
        if re.search(pattern, key):
            return {"id": fam_id, "label": label}
    return {"id": "other", "label": "Other"}


def plan_name_of(solution):
    """'OpenCode Go (DeepSeek V4 Flash)' -> 'OpenCode Go'.

    A trailing parenthetical is only dropped when it is not a price, because
    'ChatGPT Pro ($100)' and 'ChatGPT Pro ($200)' are different products. The
    price is then written without brackets, because the master CSV spells the
    same plan both ways ('ChatGPT Pro ($100)' and 'ChatGPT Pro $100').
    """
    name = solution.strip()
    m = re.match(r"^(.*?)\s*\(([^)]*)\)$", name)
    if m and "$" not in m.group(2):
        name = m.group(1).strip()
    return re.sub(r"\s*\(\$(\d+)\)", r" $\1", name).strip()


PARTIAL_LINEUP_HINTS = (
    "not itemized", "not pinned", "also available", "100+ models",
    "versions not",
)


def model_of_row(row):
    """The model a master-CSV row is about, or '' when it is plan-level."""
    solution = row[COL["solution"]]
    plan = plan_name_of(solution)
    if plan == solution:
        return ""
    model = row[COL["model"]].strip()
    if not model:
        m = re.search(r"\(([^)]*)\)\s*$", solution)
        model = m.group(1) if m else ""
    model = re.sub(r"\s+benchmark$", "", model, flags=re.IGNORECASE)
    # 'GPT-5.4-mini, 20x' carries a multiplier after the model name
    model = model.split(",")[0].strip()
    return model


def model_payload(raw_name, bench_by_key, capacity, shared):
    bench = bench_by_key.get(norm_model(raw_name)) or {}
    family = family_of(raw_name)
    display = bench.get("model") or raw_name
    index = fnum(bench.get("coding_index"))
    tier = model_tier(bench) if bench else "unranked"
    scored = bench_primary_score(bench) is not None if bench else False
    return {
        "name": display,
        "family": family["id"],
        "index": index,
        "swe": fnum(bench.get("swe_verified")),
        "terminal": fnum(bench.get("terminal_bench")),
        "outputPrice": fnum(bench.get("output_price")),
        "costPerSolved": fnum(bench.get("cost_per_solved")),
        "tier": tier,
        "flash": is_strong_flash(bench, tier, scored),
        "evidence": (bench.get("evidence") or "").strip() or None,
        "capacity": capacity,
        "sharedCapacity": shared,
        "scored": scored,
    }


def is_strong_flash(bench, tier, scored):
    """The wizard's "strong flash model": cheap output AND a strong tier.

    is_flash_model() is the reports' wider cheap-plus-elite-score test, which
    accepts a model that has an index of 60+ but no SWE-bench row. The wizard
    promises a *strong* flash model, so it adds the tier floor: a cheap model
    with no coding score, or one that is only capable tier, is not counted.
    """
    if not bench or not scored:
        return False
    if tier not in ("strong", "frontier"):
        return False
    return is_flash_model(bench)


def new_plan(name, cost, row):
    return {
        "name": name,
        "provider": provider_of(name),
        "cost": cost,
        "estimate": row.get(COL["estimate"]) == "yes",
        "quotaBasis": row.get(COL["basis"]) or "",
        "notes": row.get(COL["notes"]) or "",
        "source": row.get("Source") or "",
        "concurrency": fnum(row.get("Concurrent Units")),
        "usageValue": fnum(row.get("Monthly Usage Value ($)")),
        "models": [],
        "planCapacity": None,
        "capacityBasis": "none",
        "lineupPartial": False,
    }


def add_model(plan, payload):
    """Append a model unless the lineup already has it."""
    key = norm_model(payload["name"])
    for existing in plan["models"]:
        if norm_model(existing["name"]) == key:
            # a per-model capacity is more specific than a shared plan capacity
            if payload["capacity"] and not payload["sharedCapacity"]:
                existing["capacity"] = payload["capacity"]
                existing["sharedCapacity"] = False
            return
    plan["models"].append(payload)


def collect_plans(rows, bench_by_key, families):
    """Every subscription in the master CSV -> one purchase-able plan entry."""
    plans = {}
    for row in rows:
        if row[COL["type"]] != "Subscription":
            continue
        cost = fnum(row[COL["cost"]])
        if cost is None:
            continue
        name = plan_name_of(row[COL["solution"]])
        plan = plans.setdefault(name, new_plan(name, cost, row))

        model = model_of_row(row)
        if model and not POOL_DESCRIPTOR.search(model):
            capacity = fnum(row[COL["b_req"]])
            add_model(plan, model_payload(model, bench_by_key, capacity, False))
        # Every row also carries a plan-level figure. b_req is the honest
        # monthly count; the effective capacity is the published-quota
        # fallback for plans whose rows are all pool descriptors (Awan LLM).
        for column, basis in ((COL["b_req"], "benchmark estimate"),
                              (COL["cap_mo"], "published quota"),
                              (COL["eff_cap"], "published quota")):
            value = fnum(row[column])
            if value and row.get(COL["basis"]) not in ("variable_usage", "energy",
                                                       "variable_compute",
                                                       "unlimited_usage",
                                                       "concurrency"):
                if plan["planCapacity"] is None or value > plan["planCapacity"]:
                    if plan["capacityBasis"] != "benchmark estimate":
                        plan["planCapacity"] = value
                        plan["capacityBasis"] = basis

    for fam in families:
        plan = plans.get(fam["plan"])
        if plan is None:
            continue
        if any(h in (fam.get("basis") or "") for h in PARTIAL_LINEUP_HINTS):
            plan["lineupPartial"] = True
        for model in fam["models"]:
            if POOL_DESCRIPTOR.search(model):
                continue
            shared = plan["planCapacity"] if plan["planCapacity"] else None
            add_model(plan, model_payload(
                model, bench_by_key, shared, shared is not None))

    for plan in plans.values():
        finish_plan(plan)
    return plans


def finish_plan(plan):
    """Derive the plan-level fields the wizard filters and sorts on."""
    models = plan["models"]
    capacities = [m["capacity"] for m in models if m["capacity"]]
    plan_capacity = max(capacities) if capacities else None
    if plan["planCapacity"] and (plan_capacity is None
                                 or plan["planCapacity"] > plan_capacity):
        plan_capacity = plan["planCapacity"]
    if plan_capacity and (plan["planCapacity"] == plan_capacity):
        plan["capacityBasis"] = plan["capacityBasis"] if plan["capacityBasis"] != "none" else "shared"

    scored = [m for m in models if m["index"] is not None]
    best = max(scored, key=lambda m: (TIER_RANK[m["tier"]], m["index"])) if scored else None
    any_score = [m for m in models if m["scored"]]
    strongest_any = max(any_score, key=lambda m: (
        TIER_RANK[m["tier"]],
        m["index"] if m["index"] is not None else 0,
        max(m["swe"] or 0, m["terminal"] or 0))) if any_score else None

    flash = [m for m in models if m["flash"]]
    best_flash = max(flash, key=lambda m: m["index"] or 0) if flash else None

    capacity_model = None
    if capacities:
        top = max((m for m in models if m["capacity"]),
                  key=lambda m: m["capacity"])
        capacity_model = top["name"]

    cost = plan["cost"]
    plan.update({
        "capacity": plan_capacity,
        "capacityModel": capacity_model,
        "requestsPerDollar": (plan_capacity / cost) if (cost and plan_capacity) else None,
        "free": cost == 0,
        "strength": best["index"] if best else None,
        "strengthModel": best["name"] if best else None,
        "tier": strongest_any["tier"] if strongest_any else "unranked",
        "tierModel": strongest_any["name"] if strongest_any else None,
        "hasFlash": best_flash is not None,
        "flashModel": best_flash["name"] if best_flash else None,
        "flashIndex": best_flash["index"] if best_flash else None,
        "families": sorted({m["family"] for m in models}),
        "scoredModels": len(any_score),
        "hasLineup": bool(models),
        "lineupPartial": plan["lineupPartial"] or not models,
    })
    plan["models"].sort(key=lambda m: (
        -(TIER_RANK[m["tier"]]), -(m["index"] if m["index"] is not None else -1),
        m["name"]))


def family_catalog(plans):
    """Family list for the UI, biggest lineup coverage first."""
    counts = {}
    labels = {}
    for plan in plans.values():
        for model in plan["models"]:
            labels[model["family"]] = family_of(model["name"])["label"]
            counts[model["family"]] = counts.get(model["family"], 0) + 1
    return [
        {
            "id": fam_id,
            "label": labels[fam_id],
            "models": count,
            "plans": sum(1 for p in plans.values() if fam_id in p["families"]),
        }
        for fam_id, count in sorted(counts.items(), key=lambda kv: -kv[1])
    ]


def model_catalog(plans):
    """Every model offered by any plan, for the model picker.

    One entry per model, with the number of plans that offer it. Sorted the way
    the picker shows them: strongest tier first, then highest coding index.
    """
    catalog = {}
    for plan in plans.values():
        for model in plan["models"]:
            entry = catalog.get(model["name"])
            if entry is None:
                entry = catalog[model["name"]] = {
                    "name": model["name"],
                    "family": model["family"],
                    "tier": model["tier"],
                    "index": model["index"],
                    "swe": model["swe"],
                    "outputPrice": model["outputPrice"],
                    "flash": model["flash"],
                    "plans": 0,
                }
            entry["plans"] += 1
            entry["flash"] = entry["flash"] or model["flash"]
    return sorted(catalog.values(), key=lambda m: (
        -TIER_RANK[m["tier"]],
        -(m["index"] if m["index"] is not None else -1),
        m["name"],
    ))


def build_payload():
    rows = load_rows()
    _bench_rows, bench_by_key = load_model_benchmarks()
    families = load_plan_family_models()
    plans = collect_plans(rows, bench_by_key, families)
    return {
        "generated": GENERATED_AGAINST,
        "benchmarkRequestTokens": catalog.tokens_per_request(),
        "assumptions": [
            f"One request = {catalog.tokens_per_request():,} tokens "
            f"({BENCH_INPUT_TOKENS:,} input at {BENCH_CACHE_HIT_RATE:.0%} cache hit, "
            f"{BENCH_OUTPUT_TOKENS:,} output).",
            "Capacity uses the binding published window or the provider's credit allowance.",
            f"{WORKING_DAYS_PER_MONTH} working days per month, {HOURS_PER_WORKDAY} hours "
            f"per day, {WORKING_DAYS_PER_MONTH / DAYS_PER_WEEK:.1f} working weeks per month.",
            "Prices are standard month-to-month list prices, in USD, before tax.",
        ],
        "tiers": {"frontier": TIER_FRONTIER[0], "strong": TIER_STRONG[0],
                  "capable": TIER_CAPABLE[0]},
        "families": family_catalog(plans),
        "models": model_catalog(plans),
        "plans": sorted(plans.values(), key=lambda p: p["name"].lower()),
    }


def write_payload(payload, path=OUT_FILE):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    body = json.dumps(payload, indent=1, allow_nan=False)
    with open(path, "w", encoding="utf-8") as f:
        f.write("// Generated by scripts/make_wizard.py. Do not edit by hand.\n")
        f.write("window.WIZARD_DATA = ")
        f.write(body)
        f.write(";\n")
    return path, len(payload["plans"])


def main():
    path, n_plans = write_payload(build_payload())
    print(f"{path}: {n_plans} plans")


if __name__ == "__main__":
    main()
