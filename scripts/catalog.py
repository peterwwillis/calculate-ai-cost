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


def plans():
    """Every subscription plan (see data/plans.json)."""
    return load_json("plans.json")["plans"]


def plan(plan_id):
    """Plan record by id."""
    for item in plans():
        if item["id"] == plan_id:
            return item
    raise KeyError(f"unknown plan id: {plan_id}")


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
