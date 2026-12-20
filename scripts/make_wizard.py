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

import audit
import catalog
from make_reports import (
    COL,
    BENCH_CACHE_HIT_RATE,
    BENCH_INPUT_TOKENS,
    BENCH_OUTPUT_TOKENS,
    DAYS_PER_WEEK,
    HOURS_PER_WORKDAY,
    ROOT_DIR,
    WORKING_DAYS_PER_MONTH,
    bench_primary_score,
    fnum,
    is_flash_model,
    load_model_benchmarks,
    load_plan_catalog,
    load_rows,
    model_tier,
    norm_model,
)

OUT_FILE = os.path.join(ROOT_DIR, "wizard", "data.js")
GENERATED_AGAINST = "subscription_vs_api_comparison.csv"

TIER_RANK = {"frontier": 4, "strong": 3, "capable": 2, "budget": 1, "unranked": 0}


def family_of(model_name):
    """Model family from data/models.json, falling back to 'Other'."""
    model_id = catalog.model_id_for(model_name)
    if model_id:
        entry = catalog.model(model_id)
        return {"id": entry["family"], "label": entry["family_label"]}
    return {"id": "other", "label": "Other"}


def category_tiers(scores, bench):
    """category id -> tier for one model, from its category scores.

    'coding' keeps the three-measure rule (coding index, SWE-bench Verified or
    Terminal-Bench); every other category, and the generic score, compares the
    score with the shared floors (the scores are standardised, so one floor
    set means the same in every category).
    """
    floors = catalog.benchmark_categories()["floors"]
    tiers = {}
    for category_id, score in scores.items():
        if category_id == "coding":
            tiers[category_id] = (model_tier(bench) if bench else "unranked")
            continue
        tiers[category_id] = tier_for_score(score, floors)
    return tiers


def tier_for_score(score, floors):
    """frontier / strong / capable / budget / unranked from one score."""
    if score is None or not floors:
        return "unranked"
    if score >= floors["frontier"]:
        return "frontier"
    if score >= floors["strong"]:
        return "strong"
    if score >= floors["capable"]:
        return "capable"
    return "budget"


def _floors_text(floors):
    return f"{floors['frontier']} / {floors['strong']} / {floors['capable']}"


def _coding_legend():
    """The coding tier rule in words, from data/assumptions.json."""
    tiers = catalog.assumptions()["coding_tiers"]
    order = ("frontier", "strong", "capable")
    index = " / ".join(str(tiers[t]["coding_index"]) for t in order)
    swe = " / ".join(f"{tiers[t]['swe_verified']}%" for t in order)
    terminal = "/".join(
        str(tiers[t]["terminal_bench"]) for t in order
        if tiers[t]["terminal_bench"])
    return (f"coding index \u2265 {index}, SWE-bench Verified \u2265 {swe}, "
            f"or Terminal-Bench \u2265 {terminal}%")


def category_payload():
    """Categories for the picker: labels, floors and the tier rule in words."""
    cats = catalog.benchmark_categories()
    shared_floors = cats["floors"]
    out = []
    for category in cats["categories"]:
        if category.get("rule") == "coding_tiers":
            floors = {"frontier": catalog.assumptions()["coding_tiers"]["frontier"]["coding_index"],
                      "strong": catalog.assumptions()["coding_tiers"]["strong"]["coding_index"],
                      "capable": catalog.assumptions()["coding_tiers"]["capable"]["coding_index"]}
            legend = _coding_legend()
        else:
            floors = shared_floors
            legend = f"{category['label'].lower()} score \u2265 {_floors_text(floors)}"
        out.append({
            "id": category["id"],
            "label": category["label"],
            "description": category.get("description", ""),
            "floors": floors,
            "legend": legend,
        })
    generic = cats["generic"]
    return out, {
        "id": generic["id"],
        "label": generic["label"],
        "description": generic.get("description", ""),
        "floors": shared_floors,
        "legend": (f"generic score \u2265 {_floors_text(shared_floors)} "
                   "(the mean of the model's category scores)"),
    }


def model_payload(model_id, bench_by_key, capacity, shared):
    """Wizard payload for one model id."""
    entry = catalog.model(model_id)
    bench = bench_by_key.get(norm_model(entry["name"])) or {}
    family = {"id": entry["family"], "label": entry["family_label"]}
    display = entry["name"]
    index = fnum(bench.get("coding_index"))
    tier = model_tier(bench) if bench else "unranked"
    scored = bench_primary_score(bench) is not None if bench else False
    scores = catalog.category_scores(entry)
    return {
        "name": display,
        "family": family["id"],
        "index": index,
        "swe": fnum(bench.get("swe_verified")),
        "terminal": fnum(bench.get("terminal_bench")),
        "outputPrice": fnum(bench.get("output_price")),
        "costPerSolved": fnum(bench.get("cost_per_solved")),
        "tier": tier,
        "scores": scores,
        "z": catalog.category_z_scores(entry),
        "tiers": category_tiers(scores, bench),
        "flash": is_strong_flash(bench, tier, scored),
        "evidence": (bench.get("evidence") or "").strip() or None,
        "capacity": capacity,
        "sharedCapacity": shared,
        "scored": scored,
    }


def is_strong_flash(bench, tier, scored):
    """The wizard's "strong flash model": named flash AND a strong tier.

    is_flash_model() is the name test ("flash" in the model's name). The
    wizard promises a *strong* flash model, so it adds the tier floor: a
    flash-named model with no coding score, or one that is only capable
    tier, is not counted.
    """
    if not bench or not scored:
        return False
    if tier not in ("strong", "frontier"):
        return False
    return is_flash_model(bench)


def new_plan(entry):
    """Wizard payload for one plan, from data/plans.json."""
    retrieved = (catalog.provider(entry["provider_id"])["retrieved"]
                 if entry["provider_id"] else "")
    return {
        "name": entry["name"],
        "retrieved": retrieved,
        "provider": entry["provider"],
        "cost": entry["cost"],
        "estimate": entry["estimate"],
        "quotaBasis": entry["quota_basis"],
        "notes": entry["notes"],
        "source": entry["source"],
        "concurrency": None,
        "usageValue": None,
        "models": [],
        "freeModels": list(entry.get("lineup_uncounted") or []),
        "planCapacity": None,
        "capacityBasis": "none",
        "lineupPartial": not entry["lineup_complete"],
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


def collect_plans(rows, bench_by_key, entries):
    """Every plan in data/plans.json -> one purchase-able wizard entry.

    Capacities come from the master CSV, joined on plan and model ids, so no
    plan or model name is parsed back out of a product string.
    """
    per_model = {}
    for row in rows:
        if row[COL["type"]] != "Subscription":
            continue
        plan_id = row.get(COL["plan_id"], "")
        model_id = row.get(COL["model_id"], "")
        capacity = fnum(row[COL["b_req"]])
        if plan_id and model_id and capacity:
            per_model[(plan_id, model_id)] = capacity

    plans = {}
    for entry in entries:
        plan = plans[entry["id"]] = new_plan(entry)
        # plan-level figures from any row of this plan. b_req is the honest
        # monthly count; the effective capacity is the published-quota
        # fallback for plans whose rows are all pool descriptors (Awan LLM).
        for row in rows:
            if row[COL["type"]] != "Subscription":
                continue
            if row.get(COL["plan_id"], "") != entry["id"]:
                continue
            if plan["concurrency"] is None:
                plan["concurrency"] = fnum(row.get("Concurrent Units"))
            if plan["usageValue"] is None:
                plan["usageValue"] = fnum(row.get("Monthly Usage Value ($)"))
            for column, basis in ((COL["b_req"], "benchmark estimate"),
                                  (COL["cap_mo"], "published quota"),
                                  (COL["eff_cap"], "published quota")):
                value = fnum(row[column])
                if not value or row.get(COL["basis"]) in (
                        "variable_usage", "energy", "variable_compute",
                        "unlimited_usage", "concurrency"):
                    continue
                if plan["planCapacity"] is None or value > plan["planCapacity"]:
                    if plan["capacityBasis"] != "benchmark estimate":
                        plan["planCapacity"] = value
                        plan["capacityBasis"] = basis

    for entry in entries:
        plan = plans[entry["id"]]
        row_models = set(entry["row_model_ids"])
        for model_id in entry["model_ids"]:
            if model_id in row_models:
                # the row states this model's own allowance (or that there is
                # none: a variable-usage model must not inherit the plan figure)
                add_model(plan, model_payload(
                    model_id, bench_by_key,
                    per_model.get((entry["id"], model_id)), False))
            else:
                shared = plan["planCapacity"] is not None
                add_model(plan, model_payload(
                    model_id, bench_by_key, plan["planCapacity"], shared))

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
        "hasFreeModels": bool(plan["freeModels"]),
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
                    "scores": model["scores"],
                    "z": model["z"],
                    "tiers": model["tiers"],
                    "plans": 0,
                }
            entry["plans"] += 1
            entry["flash"] = entry["flash"] or model["flash"]
    return sorted(catalog.values(), key=lambda m: (
        -TIER_RANK[m["tier"]],
        -(m["index"] if m["index"] is not None else -1),
        m["name"],
    ))


def _tier_payload(tier_name):
    """The three floors of one tier, as data/assumptions.json states them."""
    tier = catalog.assumptions()["coding_tiers"][tier_name]
    return {
        "coding_index": tier["coding_index"],
        "swe_verified": tier["swe_verified"],
        "terminal_bench": tier["terminal_bench"],
    }


def build_payload():
    warnings = audit.critical_warnings()
    rows = load_rows()
    _bench_rows, bench_by_key = load_model_benchmarks()
    entries = load_plan_catalog()
    plans = collect_plans(rows, bench_by_key, entries)
    categories, generic = category_payload()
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
        "dataWarnings": [
            {"kind": w["kind"], "provider": w["provider"], "plan": w["plan"],
             "model": w["model"], "detail": w["detail"]}
            for w in warnings
        ],
        "tiers": {
            "frontier": _tier_payload("frontier"),
            "strong": _tier_payload("strong"),
            "capable": _tier_payload("capable"),
        },
        "flash": {key: value for key, value
                  in catalog.assumptions()["flash_model"].items()
                  if not key.startswith("_")},
        "categories": categories,
        "generic": generic,
        "scale": {key: value for key, value
                  in catalog.benchmark_categories()["scale"].items()
                  if not key.startswith("_")},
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
    payload = build_payload()
    path, n_plans = write_payload(payload)
    print(f"{path}: {n_plans} plans")
    if payload["dataWarnings"]:
        print(f"CRITICAL: {len(payload['dataWarnings'])} data gaps are shown "
              "as a banner on the page")


if __name__ == "__main__":
    main()
