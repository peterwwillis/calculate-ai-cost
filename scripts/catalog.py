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
