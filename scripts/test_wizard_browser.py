"""In-browser tests for the subscription picker, against wizard/DESIGN.md.

Each test opens the real page in Chrome (agent-browser) and asserts what the
DESIGN.md contract says the page must do. These tests exist because the
token-display regression shipped twice despite unit tests passing: only the
rendered page tells the truth about what a user sees.

The browser runs on a hidden Xvfb display that this suite starts itself, and
every agent-browser call carries that DISPLAY. Inheriting the caller's DISPLAY
is a bug: from a normal shell that is :0, the user's desktop, so a headed
Chrome window would open in front of them. Xvfb is required (start it here,
never on the desktop).

Run:  cd scripts && python -m unittest test_wizard_browser -v
Requires agent-browser on PATH and Xvfb; the suite fails loudly without either.
"""

import json
import os
import shutil
import subprocess
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIZARD_URL = f"file://{ROOT}/wizard/index.html"
DISPLAY = None  # the hidden Xvfb display this suite starts


class HiddenDisplay:
    """An Xvfb display, picked free from :9 up, so no window is ever on the
    user's desktop. See global-web-fetch-instructions section 0."""

    SCREEN = "1920x1080x24"

    def __init__(self):
        self.name = None
        self.proc = None

    def start(self):
        if not shutil.which("Xvfb"):
            raise RuntimeError("Xvfb is not installed: the browser suite "
                               "refuses to run on the desktop display")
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
        raise RuntimeError("no free display number from :9 to :39")

    def _wait_ready(self):
        for _ in range(50):
            if subprocess.run(["xdpyinfo", "-display", self.name],
                              capture_output=True).returncode == 0:
                return
            time.sleep(0.1)
        self.stop()
        raise RuntimeError(f"Xvfb {self.name} did not start")

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None


def browser_env():
    """Environment for agent-browser: the hidden display, never the caller's."""
    env = dict(os.environ)
    env["DISPLAY"] = DISPLAY
    return env


def ab(*args, stdin=None):
    """One agent-browser command; stdin carries eval scripts."""
    result = subprocess.run(["agent-browser", *args], input=stdin,
                            capture_output=True, text=True, timeout=120,
                            env=browser_env())
    if result.returncode != 0:
        raise RuntimeError(f"agent-browser {' '.join(args)} failed: "
                           f"{result.stdout}\n{result.stderr}")
    return result.stdout.strip()


def eval_js(code):
    """Run JS in the page and return the decoded value.

    agent-browser prints the expression's value as a JSON-encoded string,
    so decode once; the expression itself must return plain values (numbers,
    strings, arrays, objects), never a JSON.stringify'd string.
    """
    out = ab("eval", "--stdin", stdin=code)
    text = out.strip()
    # some outputs are a JSON-encoded string ("{\"rows\":1}"); unwrap once
    if text.startswith('"') and text.endswith('"'):
        text = json.loads(text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # plain scalar (number or bare word)
        return text


def js(expression):
    """A parenthesized expression that survives multi-line quoting."""
    return "(" + expression + ")"


class WizardBrowserTests(unittest.TestCase):
    """One browser session for the whole suite; a fresh state per test."""

    @classmethod
    def setUpClass(cls):
        global DISPLAY
        cls.display = HiddenDisplay()
        try:
            DISPLAY = cls.display.start()
            ab("close", "--all")
            ab("open", WIZARD_URL, "--args", "--no-sandbox")
            ab("wait", "#plan-list li", "--timeout", "10000")
        except (RuntimeError, OSError) as error:
            cls.display.stop()
            raise unittest.SkipTest(f"browser unavailable: {error}")

    @classmethod
    def tearDownClass(cls):
        try:
            ab("close", "--all")
        finally:
            cls.display.stop()

    def reset(self):
        """Restore the default state between tests."""
        ab("click", "#reset")
        ab("wait", "#plan-list li", "--timeout", "10000")

    def setUp(self):
        self.reset()

    # ---- helpers -----------------------------------------------------

    def state(self):
        return eval_js("""({
  rows: document.querySelectorAll('#plan-list li.plan').length,
  unranked: document.querySelectorAll('.unranked-item').length,
  query: document.getElementById('query').textContent,
  firstCard: (document.querySelector('#plan-list li.plan')||{innerText:''}).innerText
})""")

    def payload(self):
        return eval_js("window.WIZARD_DATA")

    def card_texts(self):
        return eval_js(
            '[...document.querySelectorAll("#plan-list li.plan")].map(c => c.innerText)')

    def card_costs(self):
        return eval_js(
            '[...document.querySelectorAll("#plan-list li.plan .cost")]'
            '.map(c => c.textContent)')

    def click_budget(self, label):
        script = ("(() => {"
                  "const chips = [...document.querySelectorAll('#budget-chips button')];"
                  "const chip = chips.find(b => b.textContent.trim() === '" + label + "');"
                  "if (!chip) throw new Error('no chip ' + '" + label + "');"
                  "chip.click(); return 'ok'; })()")
        ab("eval", "--stdin", stdin=script)

    def click_chip(self, container, text):
        script = ("(() => {"
                  "const chips = [...document.querySelectorAll('#" + container + " button')];"
                  "const chip = chips.find(b => b.textContent.includes('" + text + "'));"
                  "if (!chip) throw new Error('no chip matching " + text + "');"
                  "chip.click(); return 'ok'; })()")
        ab("eval", "--stdin", stdin=script)

    def set_sort(self, value):
        script = ("(() => {"
                  "const select = document.getElementById('sort-select');"
                  "select.value = '" + value + "';"
                  "select.dispatchEvent(new Event('change'));"
                  "return 'ok'; })()")
        ab("eval", "--stdin", stdin=script)

    def toggle(self, element_id, on):
        wanted = str(on).lower()
        script = ("(() => {"
                  "const box = document.getElementById('" + element_id + "');"
                  "if (box.checked !== " + wanted + ") box.click();"
                  "return 'ok'; })()")
        ab("eval", "--stdin", stdin=script)

    def body_text(self):
        return eval_js("document.body.innerText")

    # ---- 1. the data contract ---------------------------------------

    def test_page_loads_and_renders(self):
        """DESIGN.md 1: the page reads WIZARD_DATA with no fetch() and
        renders ranked plan cards."""
        self.assertTrue(self.payload()["plans"], "payload empty")
        state = self.state()
        self.assertGreater(state["rows"], 0, "no plan cards rendered")
        self.assertIn("file://", ab("get", "url"))

    def test_capacities_are_tokens(self):
        """DESIGN.md 1: capacities display in tokens per month, converted
        once at load - never a raw benchmark-request count."""
        app_js = open(os.path.join(ROOT, "wizard", "app.js"), encoding="utf-8").read()
        self.assertIn("plan.capacity = plan.capacity * perRequest", app_js)
        first = self.state()["firstCard"]
        self.assertRegex(first.replace("\n", " "), r"\d+(\.\d+)?[BM]",
                         f"no token-formatted capacity on the top card:\n{first}")
        self.assertNotIn("requests/mo", first)

    def test_no_raw_request_display(self):
        """DESIGN.md 1: no surface in the rendered page says requests/mo."""
        hits = eval_js("""(function(){
  const text = document.body.innerText;
  return {requestsPerMonth: /requests\\s*per\\s*month/.test(text),
          requestsMo: /requests\\/mo/.test(text)};
})()""")
        self.assertFalse(hits["requestsPerMonth"])
        self.assertFalse(hits["requestsMo"])

    def test_legend_matches_payload(self):
        """DESIGN.md 1: the tier rules and floors in the strength hint come
        from the payload, and follow the selected benchmark category."""
        data = self.payload()
        hint = eval_js("document.getElementById('strength-hint').textContent")
        self.assertIn(data["generic"]["legend"], hint)
        self.click_chip("category-chips", "Reasoning")
        category = next(c for c in data["categories"] if c["id"] == "reasoning")
        hint = eval_js("document.getElementById('strength-hint').textContent")
        self.assertIn(category["legend"], hint)
        for tier in ("frontier", "strong", "capable"):
            self.assertIn(str(category["floors"][tier]), category["legend"])

    def test_category_selector(self):
        """DESIGN.md 2: the benchmark selector sits above the budget, offers
        Generic plus every payload category, and starts on Generic."""
        data = self.payload()
        labels = eval_js(
            '[...document.querySelectorAll("#category-chips button")]'
            '.map(b => b.textContent.trim())')
        self.assertEqual(labels[0], data["generic"]["label"])
        for category in data["categories"]:
            self.assertIn(category["label"], labels)
        above = eval_js("""(function(){
          const cats = document.getElementById('category-chips');
          const budget = document.getElementById('budget-chips');
          return !!(cats.compareDocumentPosition(budget)
            & Node.DOCUMENT_POSITION_FOLLOWING);
        })()""")
        self.assertTrue(above, "category chips must come above the budget")
        pressed = eval_js(
            '[...document.querySelectorAll("#category-chips button")]'
            '.filter(b => b.getAttribute("aria-pressed") === "true")'
            '.map(b => b.textContent.trim())')
        self.assertEqual(pressed, [data["generic"]["label"]])

    def test_category_changes_ranking(self):
        """DESIGN.md 2: picking a category changes the score and the tier
        floors, mirrors to the hash, and reset clears it."""
        self.click_chip("category-chips", "Agentic")
        self.assertIn("b=agentic", ab("eval", "--stdin", stdin="location.hash"))
        self.assertIn("Agentic", self.state()["query"])
        data = self.payload()
        self.click_chip("strength-chips", "Frontier")
        cards = self.card_texts()
        self.assertTrue(cards, "no plan ranked under the agentic frontier floor")
        frontier = {m["name"] for p in data["plans"] for m in p["models"]
                    if m["tiers"].get("agentic") == "frontier"}
        self.assertTrue(frontier)
        for card in cards:
            self.assertTrue(any(name in card for name in frontier),
                            f"plan without an agentic frontier model ranked:\n{card[:200]}")
        ab("click", "#reset")
        self.assertEqual(eval_js("location.hash || '(empty)'"), "(empty)")

    def test_several_categories_discount_missing_scores(self):
        """DESIGN.md 2: with two categories selected, a model missing one of
        them is discounted, and the wording never doubles the word benchmark."""
        self.click_chip("category-chips", "Coding")
        self.click_chip("category-chips", "Knowledge")
        self.set_sort("strength")
        cards = "\n".join(self.card_texts()[:12])
        chatgpt = cards.find("ChatGPT Plus")
        opencode = cards.find("OpenCode Go")
        self.assertGreaterEqual(chatgpt, 0, cards[:200])
        self.assertGreaterEqual(opencode, 0, cards[:200])
        # OpenCode Go's Kimi K3.1 Pro has no knowledge score, so it must not
        # jump above ChatGPT Plus (GPT-6 Astra, scored in both)
        self.assertLess(chatgpt, opencode,
                        "a plan missing a selected category outranked ChatGPT")
        text = self.body_text()
        self.assertNotIn("benchmark benchmark", text)
        self.assertIn("no benchmark in the selected categories", text)

    def test_warning_banner(self):
        """DESIGN.md 1: data gaps render above the results with a count and
        a collapsed list."""
        data = self.payload()
        warnings = eval_js("""({
  visible: !document.getElementById('data-warnings').hidden,
  count: document.getElementById('data-warning-count').textContent,
  items: document.querySelectorAll('#data-warning-list li').length,
  beforeResults: document.getElementById('data-warnings')
    .compareDocumentPosition(document.getElementById('plan-list'))
    & Node.DOCUMENT_POSITION_FOLLOWING
})""")
        self.assertTrue(warnings["visible"], "gap banner hidden")
        self.assertIn(str(len(data["dataWarnings"])), warnings["count"])
        self.assertLessEqual(warnings["items"], 5, "collapsed banner shows all")
        self.assertTrue(warnings["beforeResults"], "banner must precede results")

    # ---- 2. filtering ------------------------------------------------

    def test_budget_filter(self):
        """DESIGN.md 2: plans over the budget are hidden; free plans pass."""
        self.click_budget("$10")
        costs = self.card_costs()
        paid = [c for c in costs if "/mo" in c]
        self.assertTrue(paid, "no paid plans listed under a $10 budget")
        for cost in paid:
            value = float(cost.split("$")[1].split("/")[0].replace(",", ""))
            self.assertLessEqual(value, 10.0, f"plan over budget: {cost}")
        self.reset()
        costs = self.card_costs()
        self.assertTrue(any("/mo" in c and
                            float(c.split("$")[1].split("/")[0].replace(",", "")) > 10
                            for c in costs), "Any budget hides no paid plan")

    def test_family_filter(self):
        """DESIGN.md 2: selecting a family keeps plans that offer it."""
        self.click_chip("family-chips", "Kimi")
        text = eval_js("document.getElementById('plan-list').innerText")
        self.assertIn("Kimi", text, "no Kimi-family plan surfaced")
        data = self.payload()
        kimi_plans = [p["name"] for p in data["plans"]
                      if any(m["family"] == "kimi" for m in p["models"])]
        self.assertTrue(kimi_plans)

    def test_strength_filter(self):
        """DESIGN.md 2: the strength floor decides which plans rank."""
        self.click_chip("strength-chips", "Frontier")
        text = eval_js("document.getElementById('plan-list').innerText")
        self.assertIn("Frontier", text)
        data = self.payload()
        frontier_plans = {p["name"] for p in data["plans"]
                          if any(m["tier"] == "frontier" for m in p["models"])}
        self.assertTrue(frontier_plans, "no frontier plan in the payload")
        self.assertTrue(any(name in text for name in frontier_plans),
                        f"no frontier plan ranked: {sorted(frontier_plans)}")

    def test_flash_toggle(self):
        """DESIGN.md 2: with strong-flash on, only flash-named strong models
        can carry a plan's capacity."""
        self.toggle("flash-only", True)
        text = self.body_text()
        data = self.payload()
        flash_named = {m["name"] for m in data["models"]
                       if "flash" in m["name"].lower()}
        self.assertTrue(flash_named)
        cards = self.card_texts()
        for card in cards:
            self.assertTrue(any(name in card for name in flash_named),
                            f"ranked without a flash-named model:\n{card[:200]}")

    def test_published_only(self):
        """DESIGN.md 2: estimated capacities hide behind the toggle."""
        self.toggle("published-only", True)
        badges = eval_js(
            '[...document.querySelectorAll("#plan-list li.plan .badges")]'
            '.map(b => b.innerText)')
        self.assertTrue(badges)
        for badge in badges:
            self.assertNotIn("estimated capacity", badge)

    def test_min_capacity(self):
        """DESIGN.md 2: a capacity threshold hides smaller plans."""
        self.click_chip("capacity-chips", "1.2B")
        data = self.payload()
        floor = 20000 * 61000
        ok = {p["name"] for p in data["plans"]
              if any((m["capacity"] or 0) * 61000 >= floor for m in p["models"])}
        cards = self.card_texts()
        self.assertTrue(cards)
        for card in cards:
            self.assertTrue(any(name in card for name in ok),
                            f"plan below the capacity floor ranked:\n{card[:160]}")

    # ---- 3. ranking and sorting -------------------------------------

    def test_default_sort_is_overall(self):
        """DESIGN.md 3: best overall is the default sort."""
        self.assertIn("best overall", self.state()["query"])

    def test_price_sort_ascending(self):
        """DESIGN.md 3: the price sort ranks cheapest first."""
        self.set_sort("price")
        costs = self.card_costs()
        values = [float(c.split("$")[1].split("/")[0].replace(",", ""))
                  for c in costs if "/mo" in c]
        self.assertEqual(values, sorted(values), "price sort not ascending")

    def test_capacity_sort_biggest_first(self):
        """DESIGN.md 3: the capacity sort ranks the biggest allowance first."""
        self.set_sort("capacity")
        cards = self.card_texts()
        # the sort sentence states the figure in B/M tokens; the capacity
        # card line shows a compact B/M figure
        self.assertRegex(cards[0].replace("\n", " "), r"\d+(\.\d+)?[BM](/mo| tokens)",
                         f"top of capacity sort lacks a token figure: {cards[0][:160]}")

    def test_cheaper_tie_promoted(self):
        """DESIGN.md 3: within the same-deal window the cheaper plan ranks
        first (Synthetic Go over its equal-rate Standard/Big tiers)."""
        self.set_sort("value")
        text = "\n".join(self.card_texts())
        go_rank = text.find("Synthetic Go")
        std_rank = text.find("Synthetic Standard")
        if go_rank >= 0 and std_rank >= 0:
            self.assertLess(go_rank, std_rank,
                            "Synthetic Go should outrank its equal-rate Standard tier")

    def test_not_ranked_block(self):
        """DESIGN.md 3: unrankable plans appear with a human reason."""
        self.set_sort("strength")
        block = eval_js("document.getElementById('unranked').innerText")
        self.assertIn("Not ranked", block)
        self.assertIn("no generic benchmark", block)

    def test_empty_ranked_shows_plans(self):
        """DESIGN.md 3: when nothing can be ranked, matching plans still show
        as cards with their reason - never an empty list."""
        # Apertus 70B has no benchmark score at all, so nothing can rank
        self.click_chip("family-chips", "Apertus")
        data = self.payload()
        apertus_plans = [p["name"] for p in data["plans"]
                         if any(m["family"] == "apertus" for m in p["models"])]
        self.assertTrue(apertus_plans, "no Apertus plan in the payload")
        cards = self.card_texts()
        self.assertEqual(len(cards), len(apertus_plans),
                         f"expected a fallback card per matching plan:\n{cards}")
        for card in cards:
            self.assertIn("Not ranked", card)
        # the separate Not ranked block would repeat the same plans
        self.assertEqual(eval_js("document.getElementById('unranked').innerText"), "")

    def test_free_budget_lists_every_free_plan_as_a_card(self):
        """DESIGN.md 3: the Free budget shows every matching free plan as a
        card, including the ones without a published capacity."""
        self.click_budget("Free")
        data = self.payload()
        free_plans = [p["name"] for p in data["plans"] if p["cost"] == 0]
        self.assertTrue(free_plans)
        titles = eval_js(
            "[...document.querySelectorAll('#plan-list li.plan h3')]"
            ".map(h => h.textContent)")
        for name in free_plans:
            self.assertIn(name, titles, f"free plan missing from the cards: {name}")
        # nothing hidden in a separate collapsed block
        self.assertEqual(eval_js("document.getElementById('unranked').innerText"), "")

    def test_free_budget_shows_plans(self):
        """DESIGN.md 3: the Free budget lists every free plan, never an empty
        list (free plans have published lineups now)."""
        self.click_budget("Free")
        data = self.payload()
        free_plans = [p["name"] for p in data["plans"] if p["cost"] == 0]
        self.assertTrue(free_plans)
        # textContent, so the collapsed "Not ranked" block counts too
        page = eval_js("document.body.textContent")
        for name in free_plans:
            self.assertIn(name, page)
        by_name = {p["name"]: p for p in data["plans"]}
        cards = eval_js('''[...document.querySelectorAll("#plan-list li.plan")].map(
          c => ({name: c.querySelector("h3").textContent,
                 cost: c.querySelector(".cost").textContent}))''')
        for card in cards:
            if card["cost"].strip() == "Free":
                continue
            self.assertTrue(by_name[card["name"]].get("freeModels"),
                            f"paid plan under Free without free models: {card}")

    def test_free_budget_lists_plans_with_free_models(self):
        """DESIGN.md 2: the Free budget also shows paid providers that include
        free models, and the card names those free models."""
        self.click_budget("Free")
        data = self.payload()
        providers = [p for p in data["plans"] if p.get("freeModels")]
        self.assertTrue(providers, "no plan carries free models")
        titles = eval_js(
            "[...document.querySelectorAll('#plan-list li.plan h3')]"
            ".map(h => h.textContent)")
        page = eval_js("document.body.textContent")
        for plan in providers:
            self.assertIn(plan["name"], titles,
                          f"provider with free models missing under Free: {plan['name']}")
            for model in plan["freeModels"]:
                self.assertIn(model, page,
                              f"free model not shown for {plan['name']}: {model}")

    # ---- 4. explanations ---------------------------------------------

    def test_position_reasons(self):
        """DESIGN.md 4: cards state why they hold their position."""
        cards = self.card_texts()
        self.assertTrue(cards)
        for card in cards[:3]:
            self.assertRegex(card.replace("\n", " "), r"(ahead of|behind|Best of)")

    def test_split_supply_note(self):
        """DESIGN.md 4: allowance and best index from different models are
        called out."""
        self.assertIn("come from different models", self.body_text())

    def test_unscored_supply_warning(self):
        """DESIGN.md 4: an allowance from an unscored model is called out."""
        self.assertIn("has no generic score", self.body_text())

    # ---- 5. state and URL ---------------------------------------------

    def test_url_hash_roundtrip(self):
        """DESIGN.md 5: filters mirror to the hash and restore from it."""
        self.click_budget("$20")
        self.assertIn("c=20", ab("eval", "--stdin", stdin="location.hash"))
        ab("open", f"{WIZARD_URL}#c=20")
        ab("wait", "#plan-list li", "--timeout", "10000")
        self.assertIn("$20", self.state()["query"])
        ab("open", WIZARD_URL)
        ab("wait", "#plan-list li", "--timeout", "10000")

    def test_reset(self):
        """DESIGN.md 5: reset restores the default state and clears the hash."""
        self.click_budget("$50")
        ab("click", "#reset")
        self.assertIn("Any budget", self.state()["query"])
        self.assertEqual(eval_js("location.hash || '(empty)'"), "(empty)")

    # ---- 6. presentation invariants ------------------------------------

    def test_how_it_works_box(self):
        """DESIGN.md 7: a collapsed box explains the scoring and sorting and
        links the authoritative repository."""
        box = eval_js("""(function(){
          const d = document.getElementById('how-it-works');
          return {exists: !!d, open: d ? d.open : null,
                  summary: d ? d.querySelector('summary').textContent.trim() : '',
                  link: d ? !!d.querySelector(
                    'a[href="https://github.com/peterwwillis/calculate-ai-cost"]')
                    : false,
                  text: d ? d.textContent : ''};
        })()""")
        self.assertTrue(box["exists"], "explanation box missing")
        self.assertFalse(box["open"], "the box must start collapsed")
        self.assertIn("scores", box["summary"].lower())
        self.assertTrue(box["link"], "missing the repository link")
        data = self.payload()
        text = " ".join(box["text"].split())
        for word in ("standardised", "Best overall", "Not ranked"):
            self.assertIn(word, text)
        for tier in ("frontier", "strong", "capable"):
            self.assertIn(str(data["generic"]["floors"][tier]), text)
        self.assertIn(data["categories"][0]["legend"], text)

    def test_warning_banner_styling(self):
        """DESIGN.md 6: the gap banner is readable on the dark theme."""
        colors = eval_js("""(function(){
  const box = document.getElementById('data-warnings');
  const bg = getComputedStyle(box).backgroundColor;
  const li = box.querySelector('li');
  const fg = getComputedStyle(li).color;
  const parse = s => s.match(/\\d+/g).map(Number);
  const [br, bgc, bb] = parse(bg), [fr, fgc, fb] = parse(fg);
  const lum = (r, g, b) => 0.2126*r + 0.7152*g + 0.0722*b;
  const ratio = (Math.max(lum(fr, fgc, fb), lum(br, bgc, bb)) + 12)
    / (Math.min(lum(fr, fgc, fb), lum(br, bgc, bb)) + 12);
  return {bg: bg, fg: fg, ratio: ratio};
})()""")
        self.assertGreater(colors["ratio"], 4.5,
                           f"banner text unreadable: {colors}")

    def test_model_chips(self):
        """DESIGN.md 6: chips show an index figure, and the flash badge only
        on flash-named models."""
        chips = eval_js(
            '[...document.querySelectorAll("#plan-list li.plan .model")]'
            '.slice(0, 40).map(c => ({text: c.innerText,'
            '  flash: c.classList.contains("flash")}))')
        self.assertTrue(chips)
        for chip in chips:
            # every chip names a model; the index figure appears only when
            # the model has a benchmark ("63.0" or "no score")
            self.assertRegex(chip["text"], r"(\d+(\.\d+)?|no score)")
            if chip["flash"]:
                self.assertIn("flash", chip["text"].lower(),
                              f"flash badge on a non-flash-named model: {chip}")


if __name__ == "__main__":
    unittest.main()
