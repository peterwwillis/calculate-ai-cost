"""Shared helpers for ``providers/<provider-id>/pull.py`` scripts.

A pull script fetches one provider's pricing source, parses the facts it can
prove, compares them with ``data/`` and prints one JSON result. The common
fetch, cache, parser and diff helpers live here so provider scripts stay small
and consistent.

Rules:
- ``data/`` is the source of truth. Pull scripts only observe and compare.
- Never invent a number. If a page is blocked or ambiguous, report
  ``needs_review``.
- Browser fetches always run on a hidden Xvfb display; no window may open on
  the user's desktop (see global-web-fetch-instructions section 0).
"""

import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.request

import catalog

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROVIDERS_DIR = os.path.join(ROOT_DIR, "providers")
CACHE_DIR = os.environ.get(
    "PROVIDER_PULL_CACHE",
    os.path.join(os.path.expanduser("~"), ".cache", "calculate-ai-cost",
                 "providers"),
)
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) Chrome/121"


class FetchError(RuntimeError):
    """A fetch mode failed; the caller may try the next mode in its chain."""


# --- provider metadata ------------------------------------------------------

def provider_record(provider_id):
    """The provider registry entry for a provider id."""
    return catalog.provider(provider_id)


def source_url(provider_id):
    """The provider's pricing source URL from data/providers.json."""
    return provider_record(provider_id)["source"]


def today():
    """Today as an ISO date string."""
    from datetime import date
    return date.today().isoformat()


# --- fetch cache and text helpers ------------------------------------------

def _cache_path(provider_id, url, mode, suffix=".txt"):
    digest = hashlib.sha256(f"{mode}:{url}".encode()).hexdigest()[:16]
    folder = os.path.join(CACHE_DIR, provider_id)
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, f"{mode}-{digest}{suffix}")


def save_snapshot(provider_id, url, mode, text, suffix=".txt"):
    """Keep the last fetched body for debugging; never used as a result."""
    path = _cache_path(provider_id, url, mode, suffix)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


def html_to_text(source):
    """Visible text from HTML: drop scripts/styles/tags and collapse spaces."""
    text = re.sub(r"<script.*?</script>", " ", source, flags=re.S | re.I)
    text = re.sub(r"<style.*?</style>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _read_response(request, timeout, label):
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status = getattr(response, "status", 200)
            body = response.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError, TimeoutError, ValueError) as exc:
        raise FetchError(f"{label} failed: {exc}") from exc
    if status != 200:
        raise FetchError(f"{label} returned HTTP {status}")
    return body


# --- fetch modes ------------------------------------------------------------

def http_get(url, provider_id, timeout=30):
    """Plain HTTP GET. Returns the decoded body."""
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,*/*"})
    body = _read_response(request, timeout, "http")
    if len(body.strip()) < 200:
        raise FetchError("http returned an empty or tiny body")
    save_snapshot(provider_id, url, "http", body, ".html")
    return body


def jina_get(url, provider_id, timeout=150, as_html=False):
    """Fetch through the r.jina.ai reader (rung 4 of the web-fetch ladder)."""
    headers = {"User-Agent": USER_AGENT}
    if as_html:
        headers["x-respond-with"] = "html"
    request = urllib.request.Request("https://r.jina.ai/" + url,
                                     headers=headers)
    body = _read_response(request, timeout, "jina-html" if as_html else "jina")
    if len(body.strip()) < 500:
        raise FetchError("jina returned a challenge page or a tiny body")
    if "Just a moment" in body[:2000]:
        raise FetchError("jina returned a Cloudflare challenge page")
    mode = "jina-html" if as_html else "jina"
    suffix = ".html" if as_html else ".md"
    save_snapshot(provider_id, url, mode, body, suffix)
    return body


class HiddenDisplay:
    """An Xvfb display picked free from :9 up, never the desktop display."""

    SCREEN = "1920x1080x24"

    def __init__(self):
        self.name = None
        self.proc = None

    def start(self):
        if not shutil.which("Xvfb"):
            raise FetchError("Xvfb is not installed; browser fetch unavailable")
        self.name = self._free_display()
        self.proc = subprocess.Popen(
            ["Xvfb", self.name, "-screen", "0", self.SCREEN],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self._wait_ready()
        return self.name

    def _free_display(self):
        for number in range(9, 40):
            name = f":{number}"
            if subprocess.run(["xdpyinfo", "-display", name],
                              capture_output=True).returncode != 0:
                return name
        raise FetchError("no free Xvfb display number from :9 to :39")

    def _wait_ready(self):
        for _ in range(50):
            if subprocess.run(["xdpyinfo", "-display", self.name],
                              capture_output=True).returncode == 0:
                return
            time.sleep(0.1)
        self.stop()
        raise FetchError(f"Xvfb {self.name} did not start")

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None


def _agent_browser(arguments, env, timeout=120):
    result = subprocess.run(
        ["agent-browser", *arguments], capture_output=True, text=True,
        timeout=timeout, env=env)
    if result.returncode != 0:
        raise FetchError(
            f"agent-browser {' '.join(arguments)} failed: "
            f"{(result.stderr or result.stdout).strip()[:300]}")
    return result.stdout.strip()


def browser_get(url, provider_id, what="html", wait_ms=3000, timeout=120):
    """Fetch a rendered page through agent-browser on a hidden Xvfb display."""
    if not shutil.which("agent-browser"):
        raise FetchError("agent-browser is not installed; browser fetch unavailable")
    display = HiddenDisplay()
    display_name = display.start()
    env = dict(os.environ)
    env["DISPLAY"] = display_name
    profile = os.path.join(CACHE_DIR, provider_id, "agent-browser-profile")
    os.makedirs(profile, exist_ok=True)
    try:
        _agent_browser(["close", "--all"], env, timeout=30)
        _agent_browser(
            ["open", url, "--headed", "--profile", profile,
             "--args", "--no-sandbox"], env, timeout=timeout)
        if wait_ms:
            time.sleep(wait_ms / 1000.0)
        command = ["get", what]
        if what in ("html", "text"):
            command.append("body")
        body = _agent_browser(command, env, timeout=timeout)
        if len(body.strip()) < 200:
            raise FetchError("browser returned an empty or tiny body")
        save_snapshot(provider_id, url, f"browser-{what}", body, ".html")
        return body
    except (OSError, subprocess.SubprocessError) as exc:
        raise FetchError(f"browser fetch failed: {exc}") from exc
    finally:
        try:
            _agent_browser(["close", "--all"], env, timeout=30)
        except (FetchError, OSError, subprocess.SubprocessError):
            pass
        display.stop()


def fetch_page(url, provider_id, chain=("http",), **kwargs):
    """Try each fetch mode in order and return ``(body, mode)``."""
    errors = []
    for mode in chain:
        try:
            if mode == "http":
                return http_get(url, provider_id, **kwargs), mode
            if mode == "jina":
                return jina_get(url, provider_id, **kwargs), mode
            if mode == "jina-html":
                return jina_get(url, provider_id, as_html=True, **kwargs), mode
            if mode == "browser":
                return browser_get(url, provider_id, **kwargs), mode
            raise FetchError(f"unknown fetch mode: {mode}")
        except FetchError as exc:
            errors.append(f"{mode}: {exc}")
    raise FetchError("; ".join(errors) or "no fetch modes configured")


# --- current facts and comparison ------------------------------------------

_ROW_FIELDS = (
    "model_id", "variant", "limit_per_5h", "limit_weekly", "limit_monthly",
    "limit_daily", "cost", "cost_cny", "cny_per_usd", "cost_eur",
    "usd_per_eur", "credits_monthly",
    "credits_weekly", "credits_cny", "credits_per_usd", "credit_value_usd",
    "tokens_daily", "tokens_weekly", "tokens_monthly", "energy_kwh",
    "concurrent_units", "benchmark_value_usd", "usage_budget_usd",
    "limit_budget_usd",
)


def _row_view(row):
    """Only the numeric/identity fields a pull script can realistically parse."""
    return {key: row[key] for key in _ROW_FIELDS if row.get(key) is not None}


def _plan_view(item):
    """Normalized current facts for one plan, as pull scripts observe them."""
    rows = item.get("rows", [])
    first = rows[0] if rows else {}
    view = {
        "name": item["name"],
        "cost": catalog.plan_cost(item),
        "quota_basis": (item.get("quota_basis")
                        or first.get("quota_basis", "")),
        "estimate": bool(item.get("estimate") or first.get("estimate")),
        "lineup": list(item.get("lineup", [])),
        "lineup_complete": bool(item.get("lineup_complete")),
        "lineup_uncounted": list(item.get("lineup_uncounted", [])),
        "rows": [_row_view(row) for row in rows],
    }
    # a price published in another currency is compared as published
    for key in ("cost_cny", "cny_per_usd", "cost_eur", "usd_per_eur"):
        if item.get(key) is not None:
            view[key] = item[key]
    return view


def current_provider_facts(provider_id):
    """The current ``data/plans.json`` facts for one provider."""
    plans = {}
    for item in catalog.plans():
        if item.get("provider") != provider_id:
            continue
        plans[item["id"]] = _plan_view(item)
    return {"provider": provider_id, "plans": plans}


def _same_scalar(current, observed):
    if isinstance(current, (int, float)) and isinstance(observed, (int, float)):
        return abs(float(current) - float(observed)) < 1e-6
    return current == observed


def _list_key(items):
    """A stable matching key for lists of row/plan dicts, or None."""
    if not items or not all(isinstance(item, dict) for item in items):
        return None
    for key in ("id", "model_id", "variant", "name"):
        if all(key in item for item in items):
            return key
    return None


def _compare_lists(current, observed, path, diffs):
    if all(isinstance(item, (str, int, float)) for item in observed) and \
            all(isinstance(item, (str, int, float)) for item in current):
        if sorted(current) != sorted(observed):
            diffs.append({"path": path, "current": current,
                          "observed": observed})
        return
    key = _list_key(observed) or _list_key(current)
    if key:
        current_by_key = {item.get(key): item for item in current
                          if isinstance(item, dict)}
        for item in observed:
            if not isinstance(item, dict):
                continue
            item_key = item.get(key)
            child = f"{path}[{item_key}]"
            if item_key not in current_by_key:
                diffs.append({"path": child, "current": None,
                              "observed": item})
            else:
                _compare(current_by_key[item_key], item, child, diffs)
        return
    if not _same_scalar(current, observed):
        diffs.append({"path": path, "current": current, "observed": observed})


def _compare(current, observed, path, diffs):
    if isinstance(observed, dict):
        if not isinstance(current, dict):
            diffs.append({"path": path, "current": current,
                          "observed": observed})
            return
        for key, value in observed.items():
            child = f"{path}.{key}" if path else key
            _compare(current.get(key), value, child, diffs)
        return
    if isinstance(observed, list):
        if not isinstance(current, list):
            diffs.append({"path": path, "current": current,
                          "observed": observed})
            return
        _compare_lists(current, observed, path, diffs)
        return
    if not _same_scalar(current, observed):
        diffs.append({"path": path, "current": current,
                      "observed": observed})


def compare_plans(provider_id, observed):
    """Compare observed facts with current data; only observed keys count."""
    current = current_provider_facts(provider_id)
    diffs = []
    _compare(current.get("plans", {}), observed.get("plans", {}), "plans", diffs)
    return diffs


# --- result output ----------------------------------------------------------

def result_payload(provider_id, status, **extra):
    """One JSON-safe pull result in the contract the runner expects."""
    payload = {
        "provider": provider_id,
        "status": status,
        "source": source_url(provider_id),
        "retrieved": today(),
        "fetcher": None,
        "diffs": [],
        "observed": {},
        "notes": "",
    }
    payload.update(extra)
    return payload


def emit(payload):
    """Write the result as compact, deterministic JSON to stdout."""
    print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
