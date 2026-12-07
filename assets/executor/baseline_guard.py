#!/usr/bin/env python3
"""dovahzul baseline_guard: mechanically verify that externally-landed work was not reverted.

Usage:
  python .dovahzul/baseline_guard.py [GUARD_JSON] [--json]

Default GUARD_JSON: .dovahzul/baseline_guard.json
Guard file format:
{
  "baseline": {"branch": "main", "sha": "<40-hex>"},
  "checks": [
    {"id": "G1", "type": "ancestor",     "commit": "<sha>", "why": "..."},
    {"id": "G2", "type": "file_exists",  "path": "src/a.rs"},
    {"id": "G3", "type": "file_absent",  "path": "src/legacy.rs"},
    {"id": "G4", "type": "contains",     "path": "src/a.rs", "pattern": "fn new_api", "regex": false},
    {"id": "G5", "type": "not_contains", "path": "src/a.rs", "pattern": "old_api\\(", "regex": true}
  ]
}
Paths are relative to the git repository root. Exit code: 0 = all pass, 1 = any failure.
Standard library only.
"""
import argparse
import json
import os
import re
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass


def git(args, cwd):
    try:
        p = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        return p.returncode, p.stdout.strip()
    except FileNotFoundError:
        return 127, ""


def read_content(root, path, source="worktree"):
    rel = path.replace("\\", "/")
    if source == "index":
        code, out = git(["show", f":{rel}"], root)
        return out if code == 0 else None
    full = os.path.join(root, path)
    if not os.path.isfile(full):
        return None
    with open(full, encoding="utf-8", errors="replace") as f:
        return f.read()


def path_exists(root, path, source="worktree"):
    rel = path.replace("\\", "/")
    if source == "index":
        code, _ = git(["cat-file", "-e", f":{rel}"], root)
        return code == 0
    return os.path.exists(os.path.join(root, path))


def check(c, root, source="worktree"):
    t = c.get("type")
    if t == "ancestor":
        code, _ = git(["merge-base", "--is-ancestor", c["commit"], "HEAD"], root)
        return code == 0, f"commit {c['commit'][:12]} {'is' if code == 0 else 'is NOT'} an ancestor of HEAD"
    if t == "file_exists":
        ok = path_exists(root, c["path"], source)
        return ok, f"{c['path']} ({source}) {'exists' if ok else 'is missing'}"
    if t == "file_absent":
        ok = not path_exists(root, c["path"], source)
        return ok, f"{c['path']} ({source}) {'absent' if ok else 'reappeared'}"
    if t in ("contains", "not_contains"):
        text = read_content(root, c["path"], source)
        if text is None:
            return t == "not_contains", f"{c['path']} ({source}) not found"
        pat = c["pattern"]
        try:
            found = bool(re.search(pat, text, re.M)) if c.get("regex") else (pat in text)
        except re.error as e:
            return False, f"invalid regex {pat!r}: {e}"
        ok = found if t == "contains" else not found
        return ok, f"{c['path']} ({source}) {'contains' if found else 'does not contain'} {pat!r}"
    return False, f"unknown check type {t!r}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("guard", nargs="?", default=os.path.join(".dovahzul", "baseline_guard.json"))
    ap.add_argument("--source", choices=["worktree", "index"], default="worktree",
                    help="Read files from disk worktree (default) or git staged index (for pre-commit)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not os.path.isfile(a.guard):
        if a.json:
            print(json.dumps({"error": f"guard file not found: {a.guard}", "failed": 1}, ensure_ascii=False))
        else:
            print(f"ERROR guard file not found: {a.guard}")
        return 1
    try:
        with open(a.guard, encoding="utf-8") as f:
            spec = json.load(f)
    except json.JSONDecodeError as e:
        if a.json:
            print(json.dumps({"error": f"invalid guard JSON: {e}", "failed": 1}, ensure_ascii=False))
        else:
            print(f"ERROR invalid guard JSON: {e}")
        return 1
    guard_dir = os.path.dirname(os.path.abspath(a.guard))
    code, root = git(["rev-parse", "--show-toplevel"], guard_dir)
    if code != 0:
        if os.path.basename(guard_dir) == ".dovahzul":
            root = os.path.dirname(guard_dir)
        else:
            root = os.getcwd()
    checks_spec = spec.get("checks") if isinstance(spec, dict) else None
    if not isinstance(checks_spec, list) or len(checks_spec) == 0:
        msg = "guard file defines no checks (empty or missing 'checks' array)"
        if a.json:
            print(json.dumps({"error": msg, "failed": 1}, ensure_ascii=False))
        else:
            print(f"ERROR {msg}")
        return 1
    results = []
    for i, c in enumerate(checks_spec, 1):
        try:
            ok, msg = check(c, root, source=a.source)
        except KeyError as e:
            ok, msg = False, f"missing field {e}"
        results.append({"id": c.get("id", f"G{i}"), "ok": ok, "msg": msg, "why": c.get("why", "")})
    failed = [r for r in results if not r["ok"]]
    if a.json:
        print(json.dumps({"baseline": spec.get("baseline"), "results": results, "failed": len(failed)},
                         ensure_ascii=False, indent=2))
    else:
        b = spec.get("baseline", {})
        print(f"BASELINE {b.get('branch', '?')} @ {str(b.get('sha', '?'))[:12]}")
        for r in results:
            why = f"  # {r['why']}" if r["why"] else ""
            print(f"{'PASS' if r['ok'] else 'FAIL'} {r['id']} {r['msg']}{why}")
        print(f"RESULT {'OK' if not failed else 'REGRESSION'} {len(results) - len(failed)}/{len(results)}")
        if failed:
            print("ACTION 禁止继续提交。撤销导致以上 FAIL 的改动，恢复基线能力后重新运行本脚本。")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
