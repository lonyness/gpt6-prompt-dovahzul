#!/usr/bin/env python3
"""dovahzul ledger_check: reconcile TASK_LEDGER.md with git history (executor side).

Usage:
  python .dovahzul/ledger_check.py [LEDGER_PATH] [--fix] [--json]

Default LEDGER_PATH: .dovahzul/TASK_LEDGER.md
Exit codes: 0 = consistent, 1 = errors found (or fixed with --fix: still 0), 2 = warnings only.
Standard library only.
"""
import argparse
import datetime as _dt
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

ITEM_RE = re.compile(r"^(?P<indent>\s*)- \[(?P<st>[ ~xX!])\] (?P<id>W\d+(?:\.\d+)*)\b(?P<rest>.*)$")
HEAD_RE = re.compile(r"^(PHASE|CURRENT|NEXT|UPDATED|COMMIT_PREFIX|BASE_SHA):\s?(.*)$")
PHASES = {"PLANNING", "EXECUTING", "VERIFYING", "DONE", "BLOCKED"}


def run_git(args, cwd):
    try:
        out = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True,
                             encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return None
    if out.returncode != 0:
        return None
    return out.stdout


def parse(lines):
    head, items = {}, []
    for i, line in enumerate(lines):
        m = HEAD_RE.match(line.rstrip("\r\n"))
        if m and m.group(1) not in head:
            head[m.group(1)] = (i, m.group(2).strip())
            continue
        m = ITEM_RE.match(line.rstrip("\r\n"))
        if m:
            st = m.group("st").lower()
            items.append({"line": i, "id": m.group("id"), "status": st,
                          "rest": m.group("rest").strip(), "indent": m.group("indent")})
    return head, items


ID_PAT = r"(W\d+(?:\.\d+)*)"


def build_prefix_regexes(prefix_tpl):
    token = "<项ID>" if "<项ID>" in prefix_tpl else ("<ID>" if "<ID>" in prefix_tpl else None)
    if token:
        escaped = re.escape(prefix_tpl).replace(re.escape(token), ID_PAT, 1)
    else:
        escaped = re.escape(prefix_tpl) + ID_PAT
    commit_re = re.compile(r"^" + escaped)
    revert_re = re.compile(r'^Revert\s+"' + escaped)
    return commit_re, revert_re


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ledger", nargs="?", default=os.path.join(".dovahzul", "TASK_LEDGER.md"))
    ap.add_argument("--fix", action="store_true", help="rewrite ledger to match git evidence")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if not os.path.isfile(a.ledger):
        if a.json:
            print(json.dumps({"errors": [f"ledger not found: {a.ledger}"], "fatal_errors": [f"ledger not found: {a.ledger}"]}, ensure_ascii=False))
        else:
            print(f"ERROR ledger not found: {a.ledger}")
        return 1
    with open(a.ledger, encoding="utf-8") as f:
        lines = f.readlines()
    head, items = parse(lines)

    fatal_errors, fixable_errors, warns, fixes = [], [], [], []
    ledger_dir = os.path.dirname(os.path.abspath(a.ledger))
    root = (run_git(["rev-parse", "--show-toplevel"], ledger_dir) or "").strip() or None

    for key in ("PHASE", "CURRENT", "NEXT", "UPDATED"):
        if key not in head:
            fatal_errors.append(f"header line missing: {key}:")
    phase = head.get("PHASE", (None, ""))[1]
    if phase and phase not in PHASES:
        fatal_errors.append(f"invalid PHASE '{phase}', allowed: {sorted(PHASES)}")
    if not items:
        fatal_errors.append("no task items found (format: '- [ ] W1.1 description')")

    ids = [it["id"] for it in items]
    dup = sorted({x for x in ids if ids.count(x) > 1})
    if dup:
        fatal_errors.append(f"duplicate item ids: {dup}")

    prefix_tpl = head.get("COMMIT_PREFIX", (None, "[<项ID>]"))[1] or "[<项ID>]"
    commit_re, revert_re = build_prefix_regexes(prefix_tpl)
    base_sha = head.get("BASE_SHA", (None, ""))[1]

    # git evidence (scoped to BASE_SHA..HEAD when BASE_SHA is set; oldest -> newest stack cancellation)
    commits = {}
    last_commit = "none"
    dirty = None
    if root:
        log_args = ["log", "--format=%h\t%s"]
        if base_sha and base_sha.upper() != "NONE":
            log_args.append(f"{base_sha}..HEAD")
        else:
            log_args += ["-n", "5000"]
        log = run_git(log_args, root)
        if log is None and base_sha and base_sha.upper() != "NONE":
            fatal_errors.append(f"invalid BASE_SHA '{base_sha}' (not found in git history)")
            log = ""
        log = log or ""
        log_lines = [ln for ln in log.splitlines() if "\t" in ln]
        if log_lines:
            h0, s0 = log_lines[0].split("\t", 1)
            last_commit = f"{h0} {s0}"
        else:
            head_ln = (run_git(["log", "--format=%h\t%s", "-n", "1"], root) or "").strip()
            if "\t" in head_ln:
                h0, s0 = head_ln.split("\t", 1)
                last_commit = f"{h0} {s0}"
        net_commits = {}
        for ln in reversed(log_lines):
            h, s = ln.split("\t", 1)
            m_rev = revert_re.match(s)
            if m_rev:
                iid = m_rev.group(1)
                if net_commits.get(iid):
                    net_commits[iid].pop()
                continue
            m_ok = commit_re.match(s)
            if m_ok:
                net_commits.setdefault(m_ok.group(1), []).append(h)
        commits = {k: v for k, v in net_commits.items() if v}
        st = run_git(["status", "--porcelain"], root)
        if st is not None:
            rel_ledger = os.path.relpath(os.path.abspath(a.ledger), root).replace("\\", "/")
            changed = [l for l in st.splitlines() if l.strip() and not l[3:].strip().strip('"').endswith(rel_ledger)]
            dirty = len(changed)
    else:
        warns.append("not inside a git repository: commit evidence not checked")

    for it in items:
        has = it["id"] in commits
        if it["status"] == "x" and root and not has:
            if "| diff:" in it["rest"] or "| staged:" in it["rest"]:
                warns.append(f"{it['id']} marked [x] with diff/staged evidence only (no commit)")
            else:
                fixable_errors.append(f"{it['id']} marked [x] but no active commit matching {prefix_tpl} -> should be [ ]")
                if a.fix:
                    it["status"] = " "
                    fixes.append(f"{it['id']}: [x] -> [ ]")
        elif it["status"] in (" ", "~") and has:
            warns.append(f"{it['id']} has commit {commits[it['id']][0]} but is [{it['status']}] -> should be [x]")
            if a.fix:
                fixes.append(f"{it['id']}: [{it['status']}] -> [x]")
                it["status"] = "x"

    inprog = [it["id"] for it in items if it["status"] == "~"]
    if len(inprog) > 1:
        fixable_errors.append(f"more than one [~] item: {inprog}")
        if a.fix:
            for it in items:
                if it["status"] == "~" and it["id"] != inprog[0]:
                    it["status"] = " "
                    fixes.append(f"{it['id']}: [~] -> [ ] (only one in-progress allowed)")

    open_items = [it for it in items if it["status"] in ("~", " ")]
    expected = next((it for it in items if it["status"] == "~"), None) or (open_items[0] if open_items else None)
    current = head.get("CURRENT", (None, ""))[1]
    exp_id = expected["id"] if expected else "NONE"
    if current != exp_id:
        if expected is None and current in ("", "NONE", "DONE"):
            pass
        else:
            fixable_errors.append(f"CURRENT is '{current}', expected '{exp_id}'")
            if a.fix and "CURRENT" in head:
                fixes.append(f"CURRENT: {current} -> {exp_id}")

    done = sum(1 for it in items if it["status"] == "x")
    blocked = sum(1 for it in items if it["status"] == "!")
    if phase == "DONE" and (open_items or blocked):
        fatal_errors.append(f"PHASE is DONE but {len(open_items)} open and {blocked} blocked item(s) remain")
    new_phase = phase
    if a.fix and not fatal_errors and not open_items and items and phase in ("EXECUTING", "PLANNING"):
        if not blocked:
            new_phase = "VERIFYING"
            fixes.append(f"PHASE: {phase} -> VERIFYING (all items done; run full regression REG-01)")

    next_line = head.get("NEXT", (None, ""))[1]

    if a.fix and fixes and not fatal_errors:
        stamp = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
        for it in items:
            ln = lines[it["line"]]
            eol = "\r\n" if ln.endswith("\r\n") else "\n"
            rest = (" " + it["rest"]) if it["rest"] else ""
            lines[it["line"]] = f"{it['indent']}- [{it['status']}] {it['id']}{rest}{eol}"

        def set_head(key, val):
            if key in head:
                i = head[key][0]
                eol = "\r\n" if lines[i].endswith("\r\n") else "\n"
                lines[i] = f"{key}: {val}{eol}"

        if current != exp_id:
            set_head("CURRENT", exp_id)
            if expected is not None:
                next_line = f"执行 {expected['id']}：{expected['rest'].split('|')[0].strip()}"
            else:
                next_line = "运行账本第 4 节全部验证命令（全量回归）"
            set_head("NEXT", next_line)
        set_head("PHASE", new_phase)
        set_head("UPDATED", stamp)
        tmp_path = a.ledger + ".tmp"
        with open(tmp_path, "w", encoding="utf-8", newline="") as f:
            f.writelines(lines)
        os.replace(tmp_path, a.ledger)
        current = exp_id
        phase = new_phase

    all_errors = fatal_errors + ([] if a.fix else fixable_errors)
    result = {
        "resume": [
            f"RESUME PHASE={phase} CURRENT={current}",
            f"DONE={done}/{len(items)} BLOCKED={blocked}",
            f"LAST_COMMIT={last_commit}",
            f"NEXT={next_line}",
        ],
        "dirty_files": dirty,
        "errors": all_errors, "fatal_errors": fatal_errors, "warnings": warns, "fixes": fixes,
    }
    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for l in result["resume"]:
            print(l)
        if dirty:
            print(f"INFO working tree has {dirty} uncommitted change(s) besides the ledger")
        for e in all_errors:
            print(f"ERROR {e}")
        for w in warns:
            print(f"WARN {w}")
        for x in fixes:
            print(f"FIXED {x}")
        if fixable_errors and not a.fix:
            print("HINT run again with --fix to rewrite the ledger from git evidence")
    if a.fix:
        return 1 if fatal_errors else 0
    return 1 if all_errors else (2 if warns else 0)


if __name__ == "__main__":
    sys.exit(main())
