# Contributing to GPT-6 Prompt Engineering · Dovahzul

Thanks for helping make literal coding agents less painful to work with!

## High-Value Contributions

1. **Real-world Failure Modes** (`references/failure-modes.md`):
   - Share concrete cases where Codex / GPT-6 Astra & Sol / Claude Code / Grok Build / Antigravity drifted, stalled, cheated on tests, or broke after context compaction, along with the clause that fixed it.
2. **Atomic Clauses & Skeletons** (`references/clauses.md`, `references/skeletons.md`):
   - Keep clauses short, unambiguous, and Codex-dialect compliant (`references/codex-dialect.md`).
   - If a new clause can conflict with existing clauses, add a conflict check in `scripts/lint_prompt.py`.
3. **Examples** (`examples/`):
   - Add before/after pairs (`casual prompt -> Dovahzul output`) wrapped in `<!-- dovahzul-prompt level=L2 -->` so `validate_skill.py` lints them automatically.
4. **Scripts** (`scripts/`, `assets/executor/`):
   - **Python 3 standard library only** (zero third-party dependencies).
   - Must work on Linux, macOS, and Windows.

## Before Opening a PR

Run the self-validation script and ensure exit code `0`:

```bash
python scripts/validate_skill.py
```

Check that:
- `SKILL.md` stays concise (≤ 260 lines; put details in `references/`).
- All scripts compile cleanly.
- All example prompts pass `scripts/lint_prompt.py` with `0` errors.
