#!/usr/bin/env python3
"""Run provider pull scripts and report which providers changed.

Default selection is providers past ``provider_stale_after_days``. Use
``--provider ID`` for one provider or ``--all`` for every provider in
``data/providers.json``. Each provider's script is
``providers/<provider-id>/pull.py`` and prints one JSON result (see
``scripts/provider_pull.py`` and ``providers/README.md``).

The runner is deliberately read-only by default. ``--update-dates`` advances
``retrieved`` dates for providers whose pull script reports ``unchanged``.
"""

import argparse
import json
import os
import subprocess
import sys
from datetime import date

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(ROOT_DIR, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import catalog

PROVIDERS_DIR = os.path.join(ROOT_DIR, "providers")


def provider_ids():
    return [provider["id"] for provider in catalog.providers()]


def stale_provider_ids(as_of=None):
    """Providers past the staleness limit (or missing a retrieval date)."""
    as_of = as_of or date.today()
    limit = catalog.assumptions()["provider_stale_after_days"]
    stale = []
    for provider in catalog.providers():
        retrieved = provider.get("retrieved")
        if not retrieved:
            stale.append(provider["id"])
            continue
        age = (as_of - date.fromisoformat(retrieved)).days
        if age > limit:
            stale.append(provider["id"])
    return stale


def select_providers(args, as_of=None):
    if args.all:
        return provider_ids()
    if args.provider:
        known = set(provider_ids())
        unknown = [pid for pid in args.provider if pid not in known]
        if unknown:
            raise SystemExit("unknown provider id(s): " + ", ".join(unknown))
        return list(dict.fromkeys(args.provider))
    return stale_provider_ids(as_of)


def script_path(provider_id):
    return os.path.join(PROVIDERS_DIR, provider_id, "pull.py")


def run_provider(provider_id, timeout=180):
    """Run one pull script and return a normalized result dict."""
    script = script_path(provider_id)
    if not os.path.exists(script):
        return {
            "provider": provider_id,
            "status": "no_script",
            "fetcher": None,
            "diffs": [],
            "notes": f"missing {os.path.relpath(script, ROOT_DIR)}",
        }
    try:
        completed = subprocess.run(
            [sys.executable, script], cwd=ROOT_DIR, capture_output=True,
            text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {
            "provider": provider_id,
            "status": "error",
            "fetcher": None,
            "diffs": [],
            "notes": f"timed out after {timeout}s",
        }
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip().splitlines()
        return {
            "provider": provider_id,
            "status": "error",
            "fetcher": None,
            "diffs": [],
            "notes": f"exit {completed.returncode}: "
                     + (detail[-1][:240] if detail else "no output"),
        }
    try:
        result = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        return {
            "provider": provider_id,
            "status": "error",
            "fetcher": None,
            "diffs": [],
            "notes": f"pull.py did not print JSON: {exc}; "
                     f"stdout starts {completed.stdout[:160]!r}",
        }
    result.setdefault("provider", provider_id)
    result.setdefault("fetcher", None)
    result.setdefault("diffs", [])
    result.setdefault("notes", "")
    if result.get("status") not in (
            "unchanged", "changed", "needs_review", "error"):
        result["status"] = "error"
        result["notes"] = "invalid status from pull.py"
    return result


def update_provider_dates(results):
    """Advance retrieved dates for unchanged results; returns updated ids."""
    path = os.path.join(catalog.DATA_DIR, "providers.json")
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    updated = []
    for result in results:
        if result.get("status") != "unchanged":
            continue
        new_date = result.get("retrieved")
        if not new_date:
            continue
        try:
            date.fromisoformat(new_date)
        except ValueError:
            continue
        for provider in data["providers"]:
            if provider["id"] != result["provider"]:
                continue
            if (provider.get("retrieved") or "") < new_date:
                provider["retrieved"] = new_date
                updated.append(provider["id"])
    if updated:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    return updated


def print_summary(results):
    width = max([len("provider"), *[len(r["provider"]) for r in results]]) \
        if results else len("provider")
    print(f"{'provider':<{width}}  {'status':<12}  {'fetcher':<10}  "
          f"{'diffs':>5}  notes")
    for result in results:
        diffs = len(result.get("diffs") or [])
        notes = (result.get("notes") or "").replace("\n", " ")
        print(f"{result['provider']:<{width}}  "
              f"{result.get('status', 'error'):<12}  "
              f"{str(result.get('fetcher') or '-'):<10}  "
              f"{diffs:>5}  {notes[:160]}")
    counts = {}
    for result in results:
        status = result.get("status", "error")
        counts[status] = counts.get(status, 0) + 1
    summary = ", ".join(f"{key}={counts[key]}" for key in sorted(counts))
    print(f"Total: {len(results)} provider(s)" + (f" ({summary})" if summary else ""))


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Run providers/<id>/pull.py and summarize updates.")
    parser.add_argument("--provider", action="append", default=[],
                        help="provider id to run (repeatable)")
    parser.add_argument("--all", action="store_true",
                        help="run every provider in data/providers.json")
    parser.add_argument("--timeout", type=int, default=180,
                        help="per-provider timeout in seconds")
    parser.add_argument("--update-dates", action="store_true",
                        help="advance providers.json retrieved dates for "
                             "unchanged results")
    parser.add_argument("--json", dest="json_path",
                        help="write full results as JSON to this path")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    selected = select_providers(args)
    if not selected:
        print("No stale providers. Use --all or --provider ID to run others.")
        return 0
    results = [run_provider(pid, timeout=args.timeout) for pid in selected]
    print_summary(results)
    if args.update_dates:
        updated = update_provider_dates(results)
        if updated:
            print("Updated retrieved dates: " + ", ".join(updated))
    if args.json_path:
        with open(args.json_path, "w", encoding="utf-8") as handle:
            json.dump(results, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        print(f"Wrote {args.json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
