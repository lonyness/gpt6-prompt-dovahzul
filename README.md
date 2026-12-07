<div align="center">

<img src="assets/gpt-dragon-logo.jpg" width="180" alt="GPT-6 Prompt · Dovahzul Logo" />

# GPT-6 Prompt Engineering · Dovahzul

**Speak the Dragon Tongue to Literal Coding Agents.**  
A "Codex-Dialect" Prompt Architect Skill for **Codex (incl. GPT-6 Astra / Sol)**, **Claude Code**, **Grok Build**, and **Antigravity**.

[![Release](https://img.shields.io/github/v/release/lonyness/gpt6-prompt-dovahzul?style=flat-square&color=blue)](https://github.com/lonyness/gpt6-prompt-dovahzul/releases)
[![Validate](https://img.shields.io/github/actions/workflow/status/lonyness/gpt6-prompt-dovahzul/validate.yml?style=flat-square&label=validate)](https://github.com/lonyness/gpt6-prompt-dovahzul/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=flat-square)](LICENSE)
[![Python 3 Stdlib](https://img.shields.io/badge/Python-3%20Stdlib%20Only-3776AB?style=flat-square)](scripts/)
[![AgentSkills](https://img.shields.io/badge/Spec-agentskills.io-purple?style=flat-square)](https://agentskills.io)

**English** | [简体中文](README.zh-CN.md)

</div>

---

## Why Dovahzul?

In *The Elder Scrolls*, **Dovahzul** is the language of dragons—immensely powerful, yet rigid and literal.  
Modern high-reasoning coding agents (especially Codex) behave the same way: **literal execution, weak reading of casual human prose, and severe task drift after context compaction**.

| Common Agent Failure | How Dovahzul Fixes It |
|---|---|
| Pronouns, vague phrasing, implicit assumptions → drift or deadlock | **12 Codex-Dialect Rules**: one action per line, zero pronouns/vague words, 4 canonical constraint verbs, explicit priority |
| Long tasks hit context compaction → drops red lines, redoes finished work, re-plans from scratch | **Disk State Machine (10 mechanisms)**: self-contained ledger + `CURRENT/NEXT` single pointer + `[ItemID]` commit-evidence reconciliation |
| Stops at the planning phase waiting for approval | **Explicit `AUTO` / `GATED` mode** + strict 4-case early-stop whitelist |
| Claims "done" without running checks, or deletes assertions / adds skips to pass tests | **Mechanical command gates** + anti-cheating `TEST-01` + 3-strike circuit breaker `STOP-01` |
| Human lands a hotfix externally → agent reverts it on the next turn | **Baseline Lock Sync (Skeleton D)** + mechanical `baseline_guard.py` |

### Before vs. After (What Changes in Practice)

**Task:** *"Migrate `user`, `order`, and `billing` REST routes to axum, keep old routes, add tests."*

| Step | Without Dovahzul (Casual Prompt) | With Dovahzul (Codex Dialect + Disk Ledger) |
|---|---|---|
| **Start** | Prints a 2-page plan and **stops to ask "Shall I proceed?"** | `MODE-AUTO` skips approval pauses and starts `W1.1` immediately |
| **Mid-run (Context Compaction)** | Forgets `user` is done, **re-reads & re-tests `user` twice**, re-plans waves | Reads `.dovahzul/TASK_LEDGER.md` → `ledger_check.py` verifies `[W1.1]` & `[W1.2]` in `git log` → resumes straight at `W2.1` |
| **Failing Test** | Deletes a flaky assertion or adds `#[ignore]` to report green | Blocked by `TEST-01`; hits 3-strike `STOP-01` → logs blocker & moves on |
| **Scope Control** | Refactors unrelated files and edits `migrations/` | `SCOPE-01` + explicit **Out of Scope** keeps diff strictly inside `src/routes_v2/` |
| **Before Sending** | Contradictory rules & vague words sneak in | `scripts/lint_prompt.py` catches rule conflicts, vague words, missing gates & leaked secrets |

> See **7 full before/after prompt transcripts** in [`examples/`](examples/), and anonymized telemetry from **18 real long-horizon Codex sessions** (328 turns, 128 compactions, 20,246 tool calls) in [`references/agent-profiles.md`](references/agent-profiles.md).

---

## One-Click Agent Self-Install (Recommended)

Copy and paste the prompt below directly to **Claude Code / Grok Build / Codex / Antigravity**. The agent will detect its own platform, install Dovahzul, and run the validation script:

```text
Install the Dovahzul skill for me. Follow these steps in order and do not skip verification:
1. Repository URL: https://github.com/lonyness/gpt6-prompt-dovahzul.git
2. Choose the global skill directory for your current agent platform:
   - Claude Code -> ~/.claude/skills/dovahzul
   - Grok Build  -> ~/.grok/skills/dovahzul
   - Codex       -> ~/.codex/skills/dovahzul
   - Antigravity -> ~/.agents/skills/dovahzul
3. If the target directory already exists, run `git pull --ff-only` inside it; otherwise run `git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git <target_dir>`.
4. Inside `<target_dir>`, run `python scripts/validate_skill.py` (or `py -3 scripts/validate_skill.py` on Windows if `python` is unavailable) and verify exit code 0 with `PASS` in output.
5. Report: installed path, short git commit SHA, and the `validate_skill.py` output.
```

---

## Manual Installation

Follows the open [agentskills.io](https://agentskills.io) progressive-disclosure spec. Zero third-party dependencies (Git + Python 3 stdlib only).

<details open>
<summary><b>1. Claude Code</b></summary>

- **Global** (all projects):
  ```bash
  # macOS / Linux
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git ~/.claude/skills/dovahzul
  ```
  ```powershell
  # Windows PowerShell
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git "$HOME\.claude\skills\dovahzul"
  ```
- **Project-level** (current repository only):
  ```bash
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git .claude/skills/dovahzul
  ```

</details>

<details open>
<summary><b>2. Grok Build</b></summary>

- **Global** (recommended: `~/.grok/skills/`; Grok Build also natively reads `~/.agents/skills/` and `~/.claude/skills/`):
  ```bash
  # macOS / Linux
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git ~/.grok/skills/dovahzul
  ```
  ```powershell
  # Windows PowerShell
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git "$HOME\.grok\skills\dovahzul"
  ```
- **Project-level**:
  ```bash
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git .grok/skills/dovahzul
  ```
- **Custom path** (optional, in `~/.grok/config.toml`):
  ```toml
  [skills]
  paths = ["~/my-skills"]
  ```

</details>

<details open>
<summary><b>3. Codex (CLI / Cloud)</b></summary>

- **Global**:
  ```bash
  # macOS / Linux
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git ~/.codex/skills/dovahzul
  ```
  ```powershell
  # Windows PowerShell
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git "$HOME\.codex\skills\dovahzul"
  ```
- **Project-level**:
  ```bash
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git .codex/skills/dovahzul
  ```

</details>

<details open>
<summary><b>4. Antigravity</b></summary>

- **Global**:
  ```bash
  # macOS / Linux
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git ~/.agents/skills/dovahzul
  ```
  ```powershell
  # Windows PowerShell
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git "$HOME\.agents\skills\dovahzul"
  ```
- **Project-level**:
  ```bash
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git .agents/skills/dovahzul
  ```

</details>

### Verify & Update

```bash
cd <install_dir>
python scripts/validate_skill.py   # Expected: PASS ...
git pull --ff-only                 # Update to latest
```

---

## Core Capabilities

### The Seven Laws
1. **Codex Dialect**: one action per line, zero pronouns, zero vague words, 4 canonical constraint verbs (`MUST / MUST NOT / MAY / IF...THEN...ELSE`).
2. **Disk State Machine & Compaction Recovery**: self-contained ledger + `CURRENT/NEXT` pointer + `[ItemID]` commit evidence + `AGENTS.md` hook + 4-line resume check.
3. **Zero-Conflict & Explicit Priority**: default `Safety > Scope > Verification > Speed`.
4. **Execution Mode & Stop Whitelist**: explicit `AUTO` or `GATED`; early stop allowed only in 4 enumerated cases.
5. **Privilege Separation & Baseline Lock**: decouple high-risk ops from bulk coding; lock external changes via `BASE-01` + guard script.
6. **Mechanical Gates, Anti-Cheating & Circuit Breaker**: real command verification + `TEST-01` + 3-strike `STOP-01`.
7. **Minimal Sufficiency (L0–L3 Triage)**: no heavy state machine for tiny edits; full protocol for multi-wave work.

### 13 Scenario Skeletons (`references/skeletons.md`)

| ID | Scenario | ID | Scenario |
|---|---|---|---|
| **A** | Long-horizon multi-wave implementation / migration (L2–L3) | **H** | Performance optimization (baseline + revert threshold) |
| **B** | Strict read-only audit / PR review (`RO-01`) | **I** | Greenfield feature with phase gating (`GATED`) |
| **C** | Closed-loop bug fix + real-environment verification | **J** | Contract-first refactor / cross-language parity |
| **D** | External change baseline lock sync | **K** | Multi-agent parallel sharding (file ownership table) |
| **E** | **Post-compaction / new-session resume snippet** | **L** | Generate / slim down `AGENTS.md` |
| **F** | Course correction & rollback | **M** | Migrate legacy bloated prompts to Codex dialect |
| **G** | Root-cause diagnosis (read-only, no edits) | | |

---

## Included Scripts (Python 3 Stdlib Only)

| Script | Side | Purpose |
|---|---|---|
| [`scripts/probe_repo.py`](scripts/probe_repo.py) | Authoring | Probes real fmt / lint / test / build commands, CI runs, rule files, and git state so prompts never invent commands |
| [`scripts/render_prompt.py`](scripts/render_prompt.py) | Authoring | Deterministically expands skeletons A–M with verbatim clauses from `references/clauses.md` (`--list`, `--skeleton`, `--var`) |
| [`scripts/lint_prompt.py`](scripts/lint_prompt.py) | Authoring | Mechanical prompt linter: leftover placeholders, rule conflicts, vague words/pronouns, missing commands, leaked secrets, missing `TEST-01`/`STOP-01` |
| [`scripts/init_ledger.py`](scripts/init_ledger.py) | Authoring | Generates a compliant `TASK_LEDGER.md` (with `BASE_SHA` scoping & no-overwrite guard), `AGENTS.md` hook snippet, installs executor scripts (`--install-tools`), and installs worktree-aware `pre-commit` index guard (`--install-hooks`) |
| [`scripts/baseline_snapshot.py`](scripts/baseline_snapshot.py) | Authoring | Generates Skeleton D baseline sync notice + `baseline_guard.json` from git history |
| [`scripts/validate_skill.py`](scripts/validate_skill.py) | Repo CI | Validates `SKILL.md`, compiles scripts, lints `examples/`, checks links/versions, and runs [`tests/test_scripts.py`](tests/test_scripts.py) |
| [`assets/executor/ledger_check.py`](assets/executor/ledger_check.py) | Executor | Reconciles ledger `[x]` items against `BASE_SHA..HEAD` `[ItemID]` commits (`--fix` atomic rewrite, `git revert` aware, multi-agent prefix isolated) and prints the 4-line resume check |
| [`assets/executor/baseline_guard.py`](assets/executor/baseline_guard.py) | Executor | Mechanically verifies external baseline commits/files/symbols were not reverted (`--source worktree|index`, rejects empty checks) |

---

## Quick Usage

Once installed, trigger directly in chat:

- **Long-horizon task**: *"Use dovahzul to write a prompt for Codex: migrate user, order, and billing modules to axum in waves, compaction-safe."*
- **Resume after compaction**: *"Codex just compacted and started redoing finished work. Give me a dovahzul resume snippet and course-correction prompt."*
- **Read-only audit**: *"Use dovahzul to generate a strict read-only audit prompt for TODOs, unwraps, and schema drift."*
- **Baseline lock**: *"I just pushed a manual hotfix. Use dovahzul to generate a baseline sync notice and `baseline_guard.json`."*

See complete before/after examples in [`examples/`](examples/).

---

## Repository Structure

```text
dovahzul/
├── SKILL.md                      # Seven Laws + 7-step workflow + skeleton index + output contract
├── README.md / README.zh-CN.md   # English (default) & Chinese documentation
├── CONTRIBUTING.md               # Contribution guide
├── CHANGELOG.md                  # Release notes
├── LICENSE                       # MIT License
├── references/
│   ├── codex-dialect.md          # 12 Codex-dialect rules, intensity tiers, manual checklist
│   ├── compaction-protocol.md    # 10 anti-compaction mechanisms & ledger v1 spec
│   ├── clauses.md                # 18 numbered atomic clauses
│   ├── skeletons.md              # 13 scenario skeletons (A–M)
│   ├── failure-modes.md          # 18 Codex failure symptoms (F1–F18) → root cause → clauses
│   └── agent-profiles.md         # Codex / Claude Code / Grok Build / Antigravity + GPT-6 empirical profiles
├── assets/
│   ├── gpt-dragon-logo.jpg       # Western white dragon girl project logo
│   ├── social-preview.png        # 1280x640 GitHub Social Preview banner
│   ├── TASK_LEDGER.template.md   # Ledger template (v1)
│   ├── AGENTS.template.md        # AGENTS.md template (with ledger hook)
│   ├── REPORT.template.md        # Final report template
│   └── executor/                 # Executor-side scripts copied to target repo `.dovahzul/`
│       ├── ledger_check.py
│       └── baseline_guard.py
├── scripts/                      # Authoring & CI validation scripts
├── tests/                        # Stdlib unittest suite (test_scripts.py)
├── examples/                     # Before/after prompt examples (01–07)
└── .github/workflows/validate.yml
```

---

## License

[MIT](LICENSE)
