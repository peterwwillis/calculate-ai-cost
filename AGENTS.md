- **Agent Skills.** This project uses the [Agent Skills](https://agentskills.io/specification) open standard. When asked to perform repeated tasks, check `.agents/skills/<skill-name>/SKILL.md`. Reference: `docs/agent-skills-reference.md`

- **Before running ANY browser work, read the Xvfb instructions first.** The
  entry point for every browser or web-fetch task — `agent-browser`, Firefox,
  screenshots, browser-driven tests, anything headed — is the
  `global-web-fetch-instructions` skill
  (`~/.pi/agent/skills/global-web-fetch-instructions/SKILL.md`). Its §0 is the
  rule: start a hidden Xvfb display (free number from `:9` up), and prefix
  every browser command with `DISPLAY=:N` so no window ever appears on the
  user's desktop. Mind §0.3's daemon trap: `DISPLAY` and `--args` apply only
  to a new browser, so run `agent-browser close --all` before launching, and
  clean up with `agent-browser close --all` and `pkill -f 'Xvfb :N'` at the
  end. The `agent-browser` skill covers flags and workflow only — it does not
  cover displays, so reading it alone is not enough. Browser-driven tests
  (`scripts/test_wizard_browser.py`, `make test-browser`) are browser work and
  follow this rule too.

- **Provider, model and plan data lives in `data/` only.** `data/assumptions.json`,
  `data/providers.json`, `data/models.json` and `data/plans.json` are the single
  source of truth. `scripts/catalog.py` is the only reader of that directory.
  Never hardcode a price, quota, model list or plan in a script: edit the JSON
  and let `make` regenerate the CSV, `reports/` and `wizard/data.js`. Plan rows
  reference models by id, so nothing is matched by name. `make test` (in
  particular `scripts/test_catalog.py`) checks that every reference resolves.

- **Data gaps are never silent.** Every `make` step runs `scripts/audit.py`;
  a missing price, benchmark score, rate limit or lineup is printed as a
  `CRITICAL` line, listed in `reports/data_gaps.csv` and shown on the picker
  page. When you add data, the warnings are the worklist: fill what sources
  answer, and leave the rest visible with the reason no public source has it.
  Do not invent numbers to silence a warning.

- **Keep `CHANGELOG.md` up to date.** Any user-visible change gets an entry
  in `CHANGELOG.md`, in the same commit as the change: a new or removed
  provider, plan, model, price or quota; a new or changed report, script or
  wizard behaviour; a refreshed data source; and every correction of a wrong
  number, typo, stale price or bug. Keep one short heading per release or
  date, newest first, and write each line as what changed and why — for the
  reader who wants to know whether the numbers they are looking at moved.

- **Commit your work when you finish it.** Do not leave finished work uncommitted.
  After a change is complete and its checks pass, make one or more commits
  yourself, without being asked. Rules:
  - Run the project's checks first (`make test`, and `make` when data changed;
    that regenerates the CSV, `reports/`, `wizard/data.js` and the markdown
    tables) so a commit is not broken.
  - Commit generated files with the change that produced them
    (`subscription_vs_api_comparison.csv`, `reports/`, `wizard/data.js`, and the
    generated tables in `README.md` / `docs/`), never separately, so no commit
    has stale output.
  - One commit per logical change, not one commit per file. Split a mixed
    working tree into atomic commits rather than lumping it together.
  - Write the subject in the imperative mood, under ~72 characters, and explain
    *why* in the body: what was wrong, what the evidence was, what changed.
  - Do not commit secrets, credentials, or `openrouter_cache.json` refreshes that
    are unrelated to the change.
  - Never rewrite or force-push history that is already pushed.

<!-- BEGIN DINGLES INTEGRATION -->

## Issue Tracking

This project uses **dingles** for issue tracking. Read [.dingles/README.md](.dingles/README.md) for full instructions.

**IMPORTANT**: Do NOT use markdown TODOs, task lists, or external issue trackers.

**NEVER read, grep, or parse the `.dingles/` store directly** — enumerate and
search only via the CLI (`dingles list` / `ready` / `show`). The store's file
layout is an implementation detail; hand-handling it corrupts state.

**State changes:** `claim` moves an issue to in_progress, `close` closes it,
and every other transition — including reopening — is
`dingles update --status <open|in_progress|closed>`. Set the holder with
`dingles assign <id> [user]` (or `dingles unassign <id>`), set priority with
`dingles update --priority`.
A ticket another assignee holds is refused, not silently taken over: use
`--force` to take it over deliberately.

**Installed CLI help is authoritative.** These instructions and the generated
`.dingles/README.md` may describe a different dingles version than the one on PATH.
Before using an unfamiliar command or option, run `dingles <command> --help` and follow
that synopsis. After a syntax error, consult the named command's help and correct that
invocation instead of guessing a neighbouring command or positional argument.

**The issue working copy is a cache.** `.dingles/issues/` and
`.dingles/state.json` mirror the storage branch; never commit them. If they
appear in `git status`, the ignore entries are missing — `dingles doctor --fix`
repairs it, and `dingles status` reports it.

<!-- END DINGLES INTEGRATION -->
