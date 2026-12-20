"""The one reader of ``data/``.

Every script gets provider, model, plan and assumption data through this
module. Nothing else opens a file under ``data/``, so a fact lives in exactly
one place: the JSON file that records it.

Data files
----------
assumptions.json   numbers shared by every script (request profile, working
                   month, tier thresholds, budget cap)
providers.json     provider registry: id, label, source URL
models.json        every model: display name, family, OpenRouter ids, prices,
                   coding benchmark scores
plans.json         every subscription plan: cost, provider, source, notes,
                   model lineup, and the per-model rows the calculator scores

Adding a provider or plan is a data edit, not a code edit: append to the JSON
file, then rerun ``make``. ``make test`` checks the invariants (unique ids,
known provider and model references, no duplicated plan names).
"""

import json
import os
import re

DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

_cache = {}


def load_json(name):
    """Parsed contents of ``data/<name>``, cached for the process."""
    if name not in _cache:
        path = os.path.join(DATA_DIR, name)
        with open(path, encoding="utf-8") as handle:
            _cache[name] = json.load(handle)
    return _cache[name]


def assumptions():
    """Shared numeric assumptions (see data/assumptions.json)."""
    return load_json("assumptions.json")


def request_profile():
    """One coding request: input/output tokens and the assumed cache-hit rate."""
    return assumptions()["request_profile"]


def tokens_per_request():
    """Tokens in one benchmark request (input plus output)."""
    profile = request_profile()
    return profile["input_tokens"] + profile["output_tokens"]


def working_month():
    """Working-month basis for turning a rate window into a monthly figure."""
    return assumptions()["working_month"]


def providers():
    return load_json("providers.json")["providers"]


def provider(provider_id):
    """Provider record by id."""
    for item in providers():
        if item["id"] == provider_id:
            return item
    raise KeyError(f"unknown provider id: {provider_id}")


def provider_label(provider_id):
    return provider(provider_id)["label"]


def norm(name):
    """Normalised model key for loose name matching across sources."""
    text = name.strip()
    if "/" in text:
        text = text.split("/")[-1]
    text = re.sub(r":(batch|free)$", "", text, flags=re.IGNORECASE)
    # quantization/variant suffixes that would otherwise block matching
    text = re.sub(r"-(nvfp4|fp8|fp4|int8|awq|gptq)$", "", text, flags=re.IGNORECASE)
    return re.sub(r"[^a-z0-9]", "", text.lower())


def models():
    """Every model this repo knows about (see data/models.json)."""
    return load_json("models.json")["models"]


def model(model_id):
    """Model record by id."""
    for item in models():
        if item["id"] == model_id:
            return item
    raise KeyError(f"unknown model id: {model_id}")


def _model_index():
    """Map id, name, alias and normalised key -> model id."""
    if "_model_index" not in _cache:
        index = {}
        for item in models():
            for key in (item["id"], item["name"], *item.get("aliases", [])):
                index.setdefault(key, item["id"])
                index.setdefault(norm(key), item["id"])
        _cache["_model_index"] = index
    return _cache["_model_index"]


def model_id_for(name):
    """Model id for a name, alias or normalised name, or None when unknown."""
    index = _model_index()
    return index.get(name) or index.get(norm(name))


def _openrouter_index():
    """Map OpenRouter catalogue id -> model id."""
    if "_openrouter_index" not in _cache:
        _cache["_openrouter_index"] = {
            openrouter_id: item["id"]
            for item in models()
            for openrouter_id in item.get("openrouter_ids", [])
        }
    return _cache["_openrouter_index"]


def model_id_for_openrouter(openrouter_id):
    """Model id for an OpenRouter catalogue id, or '' when not tracked."""
    return _openrouter_index().get(openrouter_id, "")


def benchmark_rows():
    """Flat benchmark rows, in the shape the reports have always used."""
    rows = []
    for item in models():
        benchmark = item.get("benchmark")
        if not benchmark:
            continue
        rows.append({
            "id": item["id"],
            "model": item["name"],
            "coding_index": benchmark.get("coding_index"),
            "swe_verified": benchmark.get("swe_verified"),
            "terminal_bench": benchmark.get("terminal_bench"),
            "cost_per_solved": benchmark.get("cost_per_solved_usd"),
            "output_price": item.get("prices_per_million", {}).get("output"),
            "evidence": benchmark.get("evidence") or "",
            "basis": benchmark.get("basis") or "",
            "notes": benchmark.get("notes") or "",
        })
    return rows


def benchmark_by_key():
    """Benchmark rows keyed by normalised model name."""
    return {norm(row["model"]): row for row in benchmark_rows()}


def benchmark_categories():
    """The picker wizard's benchmark categories, their benchmarks and floors."""
    return assumptions()["benchmark_categories"]


def benchmark_statistics():
    """benchmark id -> (mean, sd) over the tracked models scored on it.

    Every benchmark is standardised against this population so a hard
    benchmark and an easy one count the same in a category score. The
    synthetic key 'coding_index' holds the same statistics for the coding
    index, so the generic score can compare coding on that scale too.
    """
    if "_benchmark_stats" not in _cache:
        values = {}
        for model in models():
            scores = (model.get("benchmark") or {}).get("scores") or {}
            for benchmark_id, value in scores.items():
                if value is not None:
                    values.setdefault(benchmark_id, []).append(value)
            index = (model.get("benchmark") or {}).get("coding_index")
            if index is not None:
                values.setdefault("coding_index", []).append(index)
        stats = {}
        for benchmark_id, xs in values.items():
            mean = sum(xs) / len(xs)
            variance = (sum((x - mean) ** 2 for x in xs) / (len(xs) - 1)
                        if len(xs) > 1 else 0.0)
            stats[benchmark_id] = (mean, variance ** 0.5)
        _cache["_benchmark_stats"] = stats
    return _cache["_benchmark_stats"]


def category_score_from_z(z, count=None):
    """Map a standard score onto the 0-100 category scale.

    A mean standard score z built on `count` benchmarks is discounted by
    sqrt(count / (count + evidence)), so a model measured once cannot lead a
    category on one easy benchmark. Callers that already discounted pass no
    count.
    """
    scale = benchmark_categories()["scale"]
    weight = 1.0
    if count:
        weight = (count / (count + scale["evidence"])) ** 0.5
    value = scale["mean"] + scale["step"] * z * weight
    return round(max(0.0, min(100.0, value)), 1)


def category_scores(model_entry):
    """category id -> score for one model record; None when unscored.

    Each benchmark is standardised against the tracked models (z = (score -
    mean) / sd), so an easy benchmark and a hard benchmark count equally, and
    a score built on few benchmarks is discounted. A category score is the
    mean of the model's standard scores on that category's benchmarks, mapped
    to 0-100. Without this, a model scored on only the easy half of a
    category (GPQA Diamond but not SimpleQA Verified) outranked a model scored
    on both. A benchmark the model was not run on is skipped, never counted as
    zero. 'coding' is the model's coding_index - the three-measure rule in
    coding_tiers stays the tier test for it. The generic score is the mean of
    the model's standardised category scores, discounted by category count.
    """
    scores, _z = category_scores_and_z(model_entry)
    return scores


def category_z_scores(model_entry):
    """category id -> standard score for one model record.

    The picker averages these when several categories are selected, so the
    coding index (which has its own 0-100 scale) is comparable with the four
    standardised categories.
    """
    _scores, z = category_scores_and_z(model_entry)
    return z


def category_scores_and_z(model_entry):
    """(category scores, category standard scores) for one model record."""
    cats = benchmark_categories()
    benchmark = model_entry.get("benchmark") or {}
    by_benchmark = benchmark.get("scores") or {}
    bench_category = {bid: meta["category"]
                      for bid, meta in cats["benchmarks"].items()}
    stats = benchmark_statistics()
    buckets = {}
    for benchmark_id, value in by_benchmark.items():
        category = bench_category.get(benchmark_id)
        mean, sd = stats.get(benchmark_id, (0.0, 0.0))
        if category and value is not None and sd:
            buckets.setdefault(category, []).append((value - mean) / sd)

    scores = {}
    z_scores = {}
    for category in cats["categories"]:
        if category.get("rule") == "coding_tiers":
            index = benchmark.get("coding_index")
            scores[category["id"]] = index
            mean, sd = stats.get("coding_index", (0.0, 0.0))
            if index is not None and sd:
                z_scores[category["id"]] = (index - mean) / sd
            continue
        zs = buckets.get(category["id"], [])
        if zs:
            weight = (len(zs) / (len(zs) + scale_evidence())) ** 0.5
            z_eff = sum(zs) / len(zs) * weight
            z_scores[category["id"]] = z_eff
            scores[category["id"]] = category_score_from_z(z_eff)
        else:
            scores[category["id"]] = None

    # The generic score is the mean of the model's standardised category
    # scores, discounted by how many categories back it: without the discount
    # a model with only a coding score (DeepSeek V4.1 Flash 1214) outranked
    # models measured in all five categories.
    generic = cats["generic"]["id"]
    if z_scores:
        count = len(z_scores)
        weight = (count / (count + scale_evidence())) ** 0.5
        generic_z = sum(z_scores.values()) / count * weight
        scores[generic] = category_score_from_z(generic_z)
    else:
        scores[generic] = None
    return scores, z_scores


def scale_evidence():
    """The evidence-discount constant from data/assumptions.json."""
    return benchmark_categories()["scale"]["evidence"]


def plans():
    """Every subscription plan (see data/plans.json)."""
    return load_json("plans.json")["plans"]


def plan(plan_id):
    """Plan record by id."""
    for item in plans():
        if item["id"] == plan_id:
            return item
    raise KeyError(f"unknown plan id: {plan_id}")


def plan_by_name(name):
    """Plan record by display name, or None."""
    for item in plans():
        if item["name"] == name:
            return item
    return None


def plan_cost(item):
    """Monthly cost in USD, converting a published CNY or EUR price when needed."""
    if item.get("cost") is not None:
        return item["cost"]
    if item.get("cost_cny") is not None and item.get("cny_per_usd"):
        return item["cost_cny"] / item["cny_per_usd"]
    if item.get("cost_eur") is not None and item.get("usd_per_eur"):
        return item["cost_eur"] * item["usd_per_eur"]
    return None


def plan_catalog():
    """Plans with resolved labels: what the reports and wizard need.

    One entry per plan: id, name, provider, monthly cost, the model ids it
    offers and their display names, plus whether that lineup is complete.
    """
    out = []
    for item in plans():
        model_ids = list(item.get("lineup", []))
        rows = item.get("rows", [])
        row_model_ids = [row["model_id"] for row in rows if row.get("model_id")]
        first_row = rows[0] if rows else {}
        cost = plan_cost(item)
        out.append({
            "id": item["id"],
            "name": item["name"],
            "provider_id": item.get("provider") or "",
            "provider": (provider_label(item["provider"])
                         if item.get("provider") else ""),
            "cost": round(cost, 2) if cost is not None else None,
            "model_ids": model_ids,
            "models": [model(model_id)["name"] for model_id in model_ids],
            "row_model_ids": row_model_ids,
            "lineup_basis": item.get("lineup_basis", ""),
            "lineup_complete": bool(item.get("lineup_complete")),
            "lineup_uncounted": list(item.get("lineup_uncounted", [])),
            "source": item.get("source", ""),
            # a plan whose rows disagree keeps the values on the rows, so the
            # plan-level display falls back to the first row
            "quota_basis": item.get("quota_basis") or first_row.get("quota_basis", ""),
            "estimate": bool(item.get("estimate") or first_row.get("estimate")),
            "notes": item.get("notes") or first_row.get("notes", ""),
        })
    return out


def plan_rows():
    """Every plan row, with the plan's shared values merged in.

    A plan states the things you buy (cost, provider, source, notes); a row
    states one published quota. The result is one dict per row, ready for the
    calculator: plan-level values first, then the row's own overrides.
    """
    structural = {"id", "name", "provider", "rows", "lineup", "lineup_basis",
                  "lineup_complete", "lineup_uncounted", "retrieved"}
    out = []
    for item in plans():
        shared = {key: value for key, value in item.items()
                  if key not in structural and value is not None}
        for row in item["rows"]:
            merged = dict(shared)
            merged.update(row)
            merged["name"] = row.get("solution") or item["name"]
            merged["plan_id"] = item["id"]
            merged["provider"] = item["provider"]
            if row.get("model_id"):
                merged["model"] = model(row["model_id"])["name"]
            else:
                merged["model"] = ""
            if row.get("notes_extra"):
                merged["notes"] = " ".join(
                    part for part in (merged.get("notes"), row["notes_extra"]) if part)
            out.append(merged)
    return out


def api_offers():
    """Hand-maintained API offers, priced per million tokens."""
    return load_json("plans.json")["api_offers"]


def api_offer(name):
    """Hand-maintained API offer by display name, or None."""
    for item in api_offers():
        if item["name"] == name:
            return item
    return None


def provider_of(name):
    """Provider label for a product name.

    Only a fallback for callers holding a bare name: plans and models carry a
    provider id, so prefer that.
    """
    for item in providers():
        # an explicit alias prefix wins over the label, so a longer product name
        # ("Ollama Cloud") can map to the shorter brand ("Ollama")
        for prefix in item.get("name_prefixes", []) + [item["label"]]:
            if name.startswith(prefix):
                return item["label"]
    return name.split(" ")[0]
