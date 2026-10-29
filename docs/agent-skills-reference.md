# Agent Skills Reference

## What are Agent Skills?

Agent Skills are an **open standard** (Apache-2.0 / CC BY 4.0) for extending AI agent capabilities with lightweight, filesystem-based procedural knowledge. They were donated by Anthropic to the Agentic AI Foundation in December 2025 and are now supported by 70+ agent platforms including Claude, ChatGPT, Cursor, GitHub Copilot, and VS Code.

### Core Concept

A **skill** is a directory containing:
```
skill-name/
├── SKILL.md          # Required: YAML frontmatter + Markdown instructions
├── scripts/          # Optional: executable code
├── references/       # Optional: documentation
├── assets/           # Optional: templates, resources
└── ...               # Any additional files
```

### SKILL.md Format

The `SKILL.md` file must contain **YAML frontmatter** followed by **Markdown content**.

#### Frontmatter Required Fields

| Field | Required | Constraints |
|-------|----------|-------------|
| `name` | Yes | 1-64 chars, lowercase alphanumeric + hyphens only, no leading/trailing hyphens |
| `description` | Yes | 1-1024 chars, must describe what it does AND when to use it |

#### Frontmatter Optional Fields

| Field | Purpose |
|-------|---------|
| `license` | Name of license or bundled file reference |
| `compatibility` | Environment requirements (max 500 chars) |
| `metadata` | Arbitrary key-value mapping for additional props |
| `allowed-tools` | Space-separated pre-approved tools (experimental) |

#### Progressive Disclosure

Skills load **incrementally** (tokens don't all load at once):
1. **Metadata** (~100 tokens) loaded at startup for discovery
2. **Instructions** (< 5,000 tokens) loaded when skill is activated
3. **Resources** (scripts/, references/, assets/) loaded on-demand as needed

### Validation

Use the official standards tool:
```bash
skills-ref validate ./my-skill
```

This checks YAML syntax, naming conventions, and file structure.

## Why Use Skills?

### Benefits

- **Reusability** — Create a skill once, reference it across multiple conversations
- **Consistency** — All agents follow the same procedures for similar tasks
- **Progressive disclosure** — Only load relevant context when needed (context efficiency)
- **Portability** — Skills are filesystem-based, portable across platforms
- **Interoperability** — Standard format means 70+ agent platforms can consume it

### When to Create a Skill

Create a skill when you have **repeated domain-specific procedures** that:
- Follow predictable steps
- Reference specific files in this repo
- Need consistent execution across multiple tasks
- Would otherwise be copied/pasted as instructions

Good candidates:
- Adding new pricing providers
- Running test suites
- Formatting code
- Deploying to production
- Performing code reviews

### When NOT to Use a Skill

- One-off tasks without patterns
- Quick lookups or fact-checking
- Tasks requiring ad-hoc instructions specific to current context

## How to Follow Agent Skills

### Step 1: Go to the Skill

When the user references or you identify a relevant task, navigate to:
```
.agents/skills/<skill-name>/SKILL.md
```

Examples in this repo:
- `.agents/skills/add-pricing-provider/SKILL.md` — adding AI pricing providers

### Step 2: Review the Frontmatter

Read the `name`, `description`, and any optional fields:
- Sanitize the `name` to lowercase alphanumeric + hyphens only
- Ensure `description` is 1-1024 chars and clearly states "what it does" + "when to use it"

### Step 3: Follow the Instructions

The SKILL.md body contains step-by-step instructions. Follow them in order:
1. Documented prerequisites/read context
2. Tools to use (e.g., `web_search`, `fetch_content`, `Bash`)
3. Files to edit (with exact paths and variable names)
4. Validation steps (e.g., `python3 scripts/calculate.py`)
5. Edge cases or failure modes

### Step 4: Use Progressive Disclosure

If instructions reference other files:
- Read them only when needed
- Use relative paths from the skill root
- Keep reference files small (ideally < 500 lines each)
- Avoid deep nesting of reference chains

### Step 5: Validate Output

After completing the skill's instructions:
- Run any specified validation commands
- Verify the CSV/output was updated correctly
- Check that files follow the repo's formatting conventions

## Pattern: Documenting Skills for This Repo

When creating or updating skills in this calculator repo, maintain consistency:

### SKILL.md Structure

1. **What I do**: High-level summary (3-5 lines)
2. **When to use me**: Specific trigger conditions
3. **Workflow**: Numbered steps with commands and file paths
4. **Examples**: (Optional) Input/output examples
5. **Troubleshooting**: Common issues and fixes

### Common Variables

In this repo, use these consistent variable names:

| Purpose | Variable | Example |
|---------|----------|---------|
| Pricing URL source | `<PROVIDER_URL>` | `https://example.com/pricing` |
| Provider name | `<PROVIDER_NAME>` | `ExampleAI` |
| Subscription file | `scripts/calculate.py` | `scripts/calculate.py` |
| Comparison docs | `docs/ai_pricing_comparison.md` | `docs/ai_pricing_comparison.md` |

### File Paths

Always reference files relative to the repo root:
- `.agents/skills/<skill>/SKILL.md` — the skill file
- `scripts/calculate.py` — main calculation script
- `docs/ai_pricing_comparison.md` — detailed pricing documentation
- `README.md` — project overview

## References

- Agent Skills Specification: https://agentskills.io/specification
- Agentic AI Foundation: https://aaif.io
- Anthropic's Agent Skills blog: https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills
- skills-ref validation tool: https://github.com/agentskills/agentskills/tree/main/skills-ref

---

*Last updated: 2025-11-24*
