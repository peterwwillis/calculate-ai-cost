"""The completeness audit: is every required fact present for every
provider, plan and model?

The 2026-12-15 failure this module exists to prevent: DeepSeek V4.1 Flash 1214
carried the largest allowance on OpenCode Go but no benchmark score, the
wizard's strong-flash filter silently dropped it, and the plan's ranking fell
through to a weaker model - with no warning anywhere in the build.

The rule now: generation may not be silent about a missing fact. Every gap the
audit finds is returned as a CRITICAL warning, printed during ``make``, written
to ``reports/data_gaps.csv`` and embedded in the wizard payload so the page
shows it. A gap that is filled removes its warning; a gap that cannot be filled
from public information stays visible with its reason.

Knowledge requirements per (provider, plan, model):

1. the model must exist in data/models.json
2. its price must be known (registry prices, or the plan row's own rates)
3. its benchmark scores must be known (measured, or an explicitly marked
   lineage estimate) - evidence D with no scores is a gap, not a value
4. the rate limit the plan applies to it must be known (a per-model row, or a
   plan-level shared allowance); a plan with no published quota is itself a gap
"""

import os
from datetime import date, timedelta

import catalog
import normalize

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAPS_CSV = os.path.join(ROOT_DIR, "reports", "data_gaps.csv")

KNOWN_KINDS = {
    "unknown-model", "no-price", "partial-price", "no-benchmark",
    "no-rate-limit", "no-model-rate-limit", "no-lineup",
    "non-comparable-units", "no-retrieval-date", "stale-provider",
}


def _plan_provider_name(plan):
    return plan.get("provider") or plan.get("provider_id") or "?"


def _plans_using_model():
    """model id -> [plan names] for every plan that offers the model."""
    usage = {}
    for plan in catalog.plans():
        for model_id in plan.get("lineup", []):
            usage.setdefault(model_id, []).append(plan["name"])
        for row in plan["rows"]:
            if row.get("model_id"):
                usage.setdefault(row["model_id"], []).append(plan["name"])
    return usage


# Fields convertible into a monthly request figure. An energy or concurrency
# figure is a real published fact but not comparable on capacity, so it must
# not silence the no-rate-limit warning.
CONVERTIBLE_FIELDS = (
    "limit_per_5h", "limit_weekly", "limit_monthly", "limit_daily",
    "credit_limit_per_5h", "credit_limit_weekly", "credit_limit_monthly",
    "credits_monthly", "credits_weekly", "tokens_daily",
    "tokens_weekly", "tokens_monthly", "benchmark_value_usd",
    "usage_budget_usd")


def _allowance_coverage(plan):
    """(covered, models_without_own_row) for one plan.

    A plan's rate-limit knowledge is complete when any of these holds:
    - a row without a model_id publishes a convertible quota (a plan-level
      published request quota, e.g. BytePlus);
    - a convertible pool is published (credit or token allowance, a dollar
      budget), which every lineup model draws from (Z.ai's credit pool);
    - every lineup model has its own row with a convertible figure
      (per-model request estimates, e.g. OpenCode Go).
    """
    rows = plan["rows"]
    row_ids = {row["model_id"] for row in rows if row.get("model_id")}
    if any(not row.get("model_id") and any(row.get(f) for f in CONVERTIBLE_FIELDS)
           for row in rows):
        return True, set()
    pool_fields = [f for f in CONVERTIBLE_FIELDS
                   if f not in ("limit_per_5h", "limit_weekly",
                                "limit_monthly", "limit_daily")]
    if any(row.get(f) for row in rows for f in pool_fields):
        return True, set()
    lineup = plan.get("lineup") or []
    if lineup and set(lineup) <= row_ids and all(
            any(row.get(f) for f in CONVERTIBLE_FIELDS)
            for row in rows if row.get("model_id")):
        return True, set()
    return False, set(lineup) - row_ids


def _no_scores(model):
    benchmark = model.get("benchmark")
    if not benchmark:
        return True
    return not any(benchmark.get(key) for key in
                   ("coding_index", "swe_verified", "terminal_bench"))


def critical_warnings(as_of=None):
    """Every missing fact, as dicts: kind, provider, plan, model, detail.

    Order is stable so diffs of data_gaps.csv stay readable: by kind, then
    provider, then plan, then model.
    """
    as_of = as_of or date.today()
    warnings = []

    def warn(kind, provider="", plan="", model="", detail=""):
        warnings.append({"kind": kind, "provider": provider, "plan": plan,
                         "model": model, "detail": detail})

    usage = _plans_using_model()
    models = {m["id"]: m for m in catalog.models()}

    # 1. every referenced model must exist
    for model_id, plan_names in sorted(usage.items()):
        if model_id not in models:
            warn("unknown-model", model=model_id,
                 detail=f"referenced by: {', '.join(sorted(plan_names))}")

    # 2/3. price and benchmark knowledge per model
    for model_id in sorted(models):
        model = models[model_id]
        plan_names = sorted(usage.get(model_id, []))
        where = f"used by: {', '.join(plan_names)}" if plan_names else "unused"

        prices = model.get("prices_per_million") or {}
        if not prices:
            warn("no-price", model=model["name"], detail=where)
        elif not (prices.get("input") and prices.get("output")):
            missing = [side for side in ("input", "cached_input", "output")
                       if not prices.get(side)]
            warn("partial-price", model=model["name"], detail=(
                f"missing {', '.join(missing)}; {where}"))

        if _no_scores(model):
            evidence = (model.get("benchmark") or {}).get("evidence") or "none"
            warn("no-benchmark", model=model["name"], detail=(
                f"evidence {evidence}, no measured or estimated coding score; {where}"))

    # 4. rate-limit knowledge per plan and per lineup model
    for plan in catalog.plans():
        provider = _plan_provider_name(plan)
        covered, missing_models = _allowance_coverage(plan)

        if plan.get("lineup") is not None and not plan["lineup"]:
            warn("no-lineup", provider=provider, plan=plan["name"], detail=(
                f"lineup not published ({plan.get('lineup_basis') or 'no basis'}); "
                "model comparison impossible for this plan"))

        if not covered:
            warn("no-rate-limit", provider=provider, plan=plan["name"], detail=(
                f"quota basis '{plan.get('quota_basis')}' publishes no numeric "
                "allowance; not comparable on capacity"))

        for model_id in plan.get("lineup", []):
            if model_id in missing_models:
                model = models.get(model_id)
                warn("no-model-rate-limit", provider=provider, plan=plan["name"],
                     model=model["name"] if model else model_id,
                     detail="in the lineup but the plan publishes no limit for it")

        # unit-mixing: a published count must be deliverable inside the plan's
        # own dollar budget at the benchmark request profile. This is the
        # OpenCode failure class: counts measured on the provider's own lighter
        # token profile cannot be compared with benchmark-derived counts.
        for row in plan["rows"]:
            basis = row.get("quota_basis") or plan.get("quota_basis")
            if basis != "published_model_estimate":
                continue
            if normalize.has_routine(provider):
                # the provider's own-profile counts are translated into
                # benchmark units by its normalization routine; the count and
                # the translation are both recorded, so no warning
                continue
            rates = (row.get("worst_case_input_price_per_million"),
                     row.get("worst_case_cached_price_per_million"),
                     row.get("worst_case_output_price_per_million"))
            budget = row.get("usage_budget_usd")
            monthly = row.get("limit_monthly")
            if not (all(rates) and budget and monthly):
                warn("no-model-rate-limit", provider=provider, plan=plan["name"],
                     model=row.get("model") or "",
                     detail="published-model row lacks the plan's rates or budget")
                continue
            profile = catalog.request_profile()
            cost = ((profile["input_tokens"] * (1 - profile["cache_hit_rate"])
                     * rates[0]
                     + profile["input_tokens"] * profile["cache_hit_rate"] * rates[1]
                     + profile["output_tokens"] * rates[2]) / 1e6)
            if monthly * cost > budget * 1.05:
                warn("non-comparable-units", provider=provider, plan=plan["name"],
                     model=row.get("model") or "", detail=(
                         f"the provider counts {monthly:,} requests/month on its own "
                         f"lighter token profile (benchmark profile would cost "
                         f"${monthly * cost:,.0f} of the ${budget:,.0f} budget); "
                         "the calculator derives a comparable figure from the "
                         "plan's dollar budget instead, so published counts are "
                         "kept in the Limit columns and never compared as-is"))

    # 5. provider data freshness
    limit = catalog.assumptions()["provider_stale_after_days"]
    for provider in catalog.providers():
        retrieved = provider.get("retrieved")
        if not retrieved:
            warn("no-retrieval-date", provider=provider["label"],
                 detail=provider["source"])
            continue
        age = (as_of - date.fromisoformat(retrieved)).days
        if age > limit:
            warn("stale-provider", provider=provider["label"], detail=(
                f"last confirmed {retrieved} ({age} days ago, limit {limit}): "
                f"{provider['source']}"))

    warnings.sort(key=lambda w: (w["kind"], w["provider"], w["plan"], w["model"]))
    return warnings


def summarize(warnings):
    """kind -> count, for one-line reporting."""
    counts = {}
    for warning in warnings:
        counts[warning["kind"]] = counts.get(warning["kind"], 0) + 1
    return counts


def format_line(warning):
    """One CRITICAL line for the build log."""
    subject = " | ".join(part for part in
                         (warning["provider"], warning["plan"], warning["model"])
                         if part)
    detail = f": {warning['detail']}" if warning["detail"] else ""
    return f"CRITICAL [{warning['kind']}] {subject or '(no subject)'}{detail}"


def write_csv(warnings, path=GAPS_CSV):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    import csv
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["Severity", "Kind", "Provider", "Plan", "Model", "Detail"])
        for warning in warnings:
            writer.writerow(["CRITICAL", warning["kind"], warning["provider"],
                             warning["plan"], warning["model"], warning["detail"]])
    return path


def report(as_of=None):
    """Run the audit, print every warning, write the CSV. Returns the list."""
    warnings = critical_warnings(as_of=as_of)
    for warning in warnings:
        print(format_line(warning))
    write_csv(warnings)
    counts = summarize(warnings)
    summary = ", ".join(f"{kind}={count}" for kind, count in sorted(counts.items()))
    if warnings:
        print(f"CRITICAL: {len(warnings)} data gaps ({summary}) - "
              f"see reports/data_gaps.csv")
    else:
        print("data audit: no gaps")
    return warnings
