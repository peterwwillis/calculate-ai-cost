- **Agent Skills.** This project uses the [Agent Skills](https://agentskills.io/specification) open standard. When asked to perform repeated tasks, check `.agents/skills/<skill-name>/SKILL.md`. Reference: `docs/agent-skills-reference.md`

- **Commit your work when you finish it.** Do not leave finished work uncommitted.
  After a change is complete and its checks pass, make one or more commits
  yourself, without being asked. Rules:
  - Run the project's checks first (`make test`, and `make calculate`,
    `make reports`, `make wizard` when data changed) so a commit is not broken.
  - Commit generated files with the change that produced them
    (`subscription_vs_api_comparison.csv`, `reports/`, `wizard/data.js`), never
    separately, so no commit has stale output.
  - One commit per logical change, not one commit per file. Split a mixed
    working tree into atomic commits rather than lumping it together.
  - Write the subject in the imperative mood, under ~72 characters, and explain
    *why* in the body: what was wrong, what the evidence was, what changed.
  - Do not commit secrets, credentials, or `openrouter_cache.json` refreshes that
    are unrelated to the change.
  - Never rewrite or force-push history that is already pushed.

- **Track work in dingles, not hand-written ticket files.** This repo uses
  [dingles](https://github.com/) (`dingles --help`) as its issue tracker. Use it
  for follow-up work, bugs you find but do not fix, and design proposals:
  ```bash
  dingles create --priority 1 "Short imperative title"   # then set the body
  dingles list --status open
  dingles show <id>
  dingles update <id> --description "..."               # or: dingles edit <id>
  dingles close --reason "..." <id>
  ```
  Do not add markdown ticket files under `docs/tickets/`; that duplicates the
  tracker and goes stale. If a plan or design needs prose, put it in an issue
  description or a doc under `docs/`, and still record the task in dingles.
  Always commit the resulting issue files with the work they describe.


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