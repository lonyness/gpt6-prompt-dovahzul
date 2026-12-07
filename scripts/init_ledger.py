#!/usr/bin/env python3
"""dovahzul init_ledger: generate a compliant TASK_LEDGER.md and optionally install executor scripts.

Usage:
  python scripts/init_ledger.py --title "迁移用户模块" --goal "完成全部接口迁移" \
    --item "W1.1 迁移 src/user/api.rs | verify: cargo test -p user" \
    --item "W1.2 迁移 src/order/api.rs | verify: cargo test -p order" \
    --verify "cargo fmt --all -- --check" --verify "cargo test --workspace" \
    --red-line "禁止修改 migrations/" \
    [--out .dovahzul/TASK_LEDGER.md] [--repo .] [--install-tools] [--print-hook]

Standard library only.
"""
import argparse
import datetime as _dt
import os
import re
import shutil
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_PATH = os.path.join(SKILL_ROOT, "assets", "TASK_LEDGER.template.md")
EXECUTOR_DIR = os.path.join(SKILL_ROOT, "assets", "executor")

AGENTS_HOOK = """## 账本钩子（长任务压缩恢复，禁止删除本节）
1. 如果文件 `{ledger_rel}` 存在，且其中 `PHASE:` 不是 `DONE`，则在做任何其他事情之前，先执行该文件第 0 节「恢复协议」。
2. 进度只以该账本和 `git log` 为准。禁止依赖对话记忆判断进度。
3. 禁止修改该账本第 1–4 节。"""


ITEM_ID_RE = re.compile(r"^W\d+(?:\.\d+)*\b")


def first_item_id(item_text):
    parts = item_text.strip().split()
    return parts[0] if parts else "W1.1"


def normalize_items(raw_items, auto_id=False):
    out = []
    for idx, raw in enumerate(raw_items, 1):
        txt = raw.strip()
        if ITEM_ID_RE.match(txt):
            out.append(txt)
        elif auto_id:
            out.append(f"W1.{idx} {txt}")
        else:
            raise ValueError(f"item {idx} missing W<wave>.<num> ID prefix: {txt!r} (expected e.g. 'W1.{idx} {txt}')")
    return out


def render_ledger(title, goal, items, verifies, red_lines, ledger_rel, commit_prefix="[<项ID>]", base_sha="NONE"):
    with open(TEMPLATE_PATH, encoding="utf-8") as f:
        tpl = f.read()
    now = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    cur = first_item_id(items[0]) if items else "W1.1"
    first_desc = items[0].split("|")[0].strip() if items else "执行第一项"
    nxt = f"执行 {first_desc}"

    goal_block = f"1. {goal}"
    red_block = "\n".join(f"{i}. {r}" for i, r in enumerate(red_lines, 1)) if red_lines else "1. TODO(user)"
    ver_block = "\n".join(f"{i}. `{v}` → 退出码 0" for i, v in enumerate(verifies, 1)) if verifies else "1. TODO(user)"
    item_block = "\n".join(f"- [ ] {it.strip()}" for it in items) if items else "- [ ] W1.1 TODO(user) | verify: TODO(user)"

    out = tpl
    for k, v in (
        ("{{TITLE}}", title),
        ("{{CURRENT}}", cur),
        ("{{NEXT}}", nxt),
        ("{{UPDATED}}", now),
        ("{{LEDGER_PATH}}", ledger_rel),
        ("{{BASE_SHA}}", base_sha or "NONE"),
        ("{{GOAL}}", goal_block),
        ("{{RED_LINES}}", red_block),
        ("{{VERIFY}}", ver_block),
        ("{{ITEMS}}", item_block),
    ):
        out = out.replace(k, v)
    if commit_prefix != "[<项ID>]":
        out = out.replace("COMMIT_PREFIX: [<项ID>]", f"COMMIT_PREFIX: {commit_prefix}", 1)
    return out


def detect_head_sha(repo_root):
    try:
        p = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo_root, capture_output=True, text=True)
        return p.stdout.strip() if p.returncode == 0 and p.stdout.strip() else "NONE"
    except (FileNotFoundError, OSError):
        return "NONE"


HOOK_START = "# dovahzul-baseline-guard start"
HOOK_SNIPPET = """# dovahzul-baseline-guard start
if [ -f ".dovahzul/baseline_guard.json" ] && [ -f ".dovahzul/baseline_guard.py" ]; then
  python3 .dovahzul/baseline_guard.py --source index .dovahzul/baseline_guard.json || python .dovahzul/baseline_guard.py --source index .dovahzul/baseline_guard.json || exit 1
fi
# dovahzul-baseline-guard end
"""


def install_pre_commit_hook(repo_root):
    try:
        p = subprocess.run(
            ["git", "rev-parse", "--git-path", "hooks"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError:
        print("ERROR git executable not found; cannot install pre-commit hook", file=sys.stderr)
        return False
    if p.returncode != 0 or not p.stdout.strip():
        print(f"ERROR not a git repository (git rev-parse --git-path hooks failed): {repo_root}", file=sys.stderr)
        return False
    hooks_rel = p.stdout.strip()
    hooks_dir = hooks_rel if os.path.isabs(hooks_rel) else os.path.join(repo_root, hooks_rel)
    os.makedirs(hooks_dir, exist_ok=True)
    hook_path = os.path.join(hooks_dir, "pre-commit")
    if os.path.isfile(hook_path):
        with open(hook_path, encoding="utf-8", errors="replace") as f:
            existing = f.read()
        if HOOK_START in existing:
            print("SKIP hook already installed")
            return True
        sep = "" if (not existing or existing.endswith("\n")) else "\n"
        new_txt = existing + sep + "\n" + HOOK_SNIPPET
    else:
        new_txt = "#!/bin/sh\n" + HOOK_SNIPPET
    with open(hook_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(new_txt)
    try:
        os.chmod(hook_path, 0o755)
    except OSError:
        pass
    print(f"INSTALLED {hook_path}")
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", required=True)
    ap.add_argument("--goal", required=True)
    ap.add_argument("--item", action="append", default=[], help="Task item, e.g. 'W1.1 desc | verify: cmd'")
    ap.add_argument("--auto-id", action="store_true", help="Auto-assign W1.1, W1.2... if --item lacks ID prefix")
    ap.add_argument("--commit-prefix", default="[<项ID>]", help="Commit prefix template, e.g. '[agentA:<项ID>]'")
    ap.add_argument("--base-sha", default="", help="Starting commit SHA (auto-detected from --repo HEAD if omitted)")
    ap.add_argument("--force", action="store_true", help="Overwrite existing ledger file at --out")
    ap.add_argument("--verify", action="append", default=[], help="Full regression command")
    ap.add_argument("--red-line", action="append", default=[], help="Red line / out-of-scope item")
    ap.add_argument("--out", default="", help="Output ledger path; if empty, prints to stdout")
    ap.add_argument("--repo", default="", help="Target repo root (used with --install-tools)")
    ap.add_argument("--install-tools", action="store_true", help="Copy executor scripts into <repo>/.dovahzul/")
    ap.add_argument("--install-hooks", action="store_true", help="Install non-destructive pre-commit baseline_guard hook")
    ap.add_argument("--print-hook", action="store_true", help="Also print AGENTS.md ledger hook snippet")
    a = ap.parse_args()

    try:
        items = normalize_items(a.item, auto_id=a.auto_id)
    except ValueError as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 1

    ledger_rel = a.out.replace("\\", "/") if a.out else ".dovahzul/TASK_LEDGER.md"
    if a.repo and a.out and os.path.isabs(a.out):
        try:
            ledger_rel = os.path.relpath(a.out, a.repo).replace("\\", "/")
        except ValueError:
            pass

    base_sha = a.base_sha or (detect_head_sha(a.repo) if a.repo else "NONE")
    content = render_ledger(
        a.title, a.goal, items, a.verify, a.red_line, ledger_rel,
        commit_prefix=a.commit_prefix, base_sha=base_sha,
    )

    if a.out:
        out_path = a.out if os.path.isabs(a.out) or not a.repo else os.path.join(a.repo, a.out)
        if os.path.exists(out_path) and not a.force:
            print(f"ERROR ledger already exists: {out_path} (pass --force to overwrite)", file=sys.stderr)
            return 1
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with open(out_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        print(f"WROTE {out_path}")
    else:
        print(content)

    if a.install_tools:
        if not a.repo:
            print("ERROR --install-tools requires --repo <path>", file=sys.stderr)
            return 1
        dst_dir = os.path.join(a.repo, ".dovahzul")
        os.makedirs(dst_dir, exist_ok=True)
        for name in ("ledger_check.py", "baseline_guard.py"):
            src = os.path.join(EXECUTOR_DIR, name)
            dst = os.path.join(dst_dir, name)
            shutil.copy2(src, dst)
            print(f"COPIED {dst}")

    if a.install_hooks:
        if not a.repo:
            print("ERROR --install-hooks requires --repo <path>", file=sys.stderr)
            return 1
        if not install_pre_commit_hook(a.repo):
            return 1

    if a.print_hook:
        print("\n--- AGENTS.md 钩子片段 ---")
        print(AGENTS_HOOK.format(ledger_rel=ledger_rel))

    return 0


if __name__ == "__main__":
    sys.exit(main())
