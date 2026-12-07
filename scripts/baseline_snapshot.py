#!/usr/bin/env python3
"""dovahzul baseline_snapshot: generate Skeleton D (Baseline Lock Sync) and baseline_guard.json.

Usage:
  python scripts/baseline_snapshot.py [REPO_PATH] [--since <base_sha>] [--protect "能力描述"] \
    [--must-exist path] [--must-contain path::pattern] [--out-guard .dovahzul/baseline_guard.json]

Standard library only.
"""
import argparse
import json
import os
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass


def git(args, cwd):
    p = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, p.stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--since", default="", help="Base commit/ref; list commits in <since>..HEAD")
    ap.add_argument("--count", type=int, default=5, help="Fallback commit count if --since is omitted")
    ap.add_argument("--protect", action="append", default=[], help="Human-readable protected capability")
    ap.add_argument("--must-exist", action="append", default=[], help="Relative path that must exist")
    ap.add_argument("--must-absent", action="append", default=[], help="Relative path that must remain absent")
    ap.add_argument("--must-contain", action="append", default=[], help="path::literal_pattern that must remain")
    ap.add_argument("--must-not-contain", action="append", default=[], help="path::literal_pattern that must not appear")
    ap.add_argument("--must-contain-regex", action="append", default=[], help="path::regex_pattern that must remain")
    ap.add_argument("--must-not-contain-regex", action="append", default=[], help="path::regex_pattern that must not appear")
    ap.add_argument("--out-guard", default="", help="Write baseline_guard.json to this path")
    a = ap.parse_args()

    code, branch = git(["rev-parse", "--abbrev-ref", "HEAD"], a.repo)
    if code != 0:
        print(f"ERROR not a git repository: {a.repo}", file=sys.stderr)
        return 1
    _, sha = git(["rev-parse", "HEAD"], a.repo)
    short_sha = sha[:8]

    log_args = ["log", "--format=%h\t%H\t%s"]
    if a.since:
        log_args.append(f"{a.since}..HEAD")
    else:
        log_args += ["-n", str(a.count)]
    _, log_out = git(log_args, a.repo)
    commits = []
    for ln in log_out.splitlines():
        if "\t" in ln:
            sh, fh, subj = ln.split("\t", 2)
            commits.append((sh, fh, subj))

    checks = [{"id": "G1", "type": "ancestor", "commit": sha, "why": f"保留基线 {short_sha}"}]
    idx = 2
    for p in a.must_exist:
        checks.append({"id": f"G{idx}", "type": "file_exists", "path": p.replace("\\", "/"), "why": "外部基线文件"})
        idx += 1
    for p in a.must_absent:
        checks.append({"id": f"G{idx}", "type": "file_absent", "path": p.replace("\\", "/"), "why": "外部基线已移除文件"})
        idx += 1

    def add_pat_checks(items_list, ctype, is_regex, why):
        nonlocal idx
        for item in items_list:
            if "::" not in item:
                print(f"WARN ignoring malformed pattern arg (expected path::pattern): {item}", file=sys.stderr)
                continue
            p, pat = item.split("::", 1)
            checks.append({"id": f"G{idx}", "type": ctype, "path": p.replace("\\", "/"),
                           "pattern": pat, "regex": is_regex, "why": why})
            idx += 1

    add_pat_checks(a.must_contain, "contains", False, "外部基线能力")
    add_pat_checks(a.must_not_contain, "not_contains", False, "外部基线禁用模式")
    add_pat_checks(a.must_contain_regex, "contains", True, "外部基线正则能力")
    add_pat_checks(a.must_not_contain_regex, "not_contains", True, "外部基线禁用正则模式")

    guard = {"baseline": {"branch": branch, "sha": sha}, "checks": checks}
    if a.out_guard:
        os.makedirs(os.path.dirname(os.path.abspath(a.out_guard)), exist_ok=True)
        with open(a.out_guard, "w", encoding="utf-8", newline="\n") as f:
            json.dump(guard, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print(f"WROTE {a.out_guard}\n")

    commit_lines = "\n".join(f"   - `{sh}` {subj}" for sh, _, subj in commits) or "   - 无"
    prot_lines = "\n".join(f"   {i}. {p}" for i, p in enumerate(a.protect, 1)) if a.protect else "   1. 以上提交引入的全部改动"
    prot_inline = "；".join(a.protect) if a.protect else "以上提交引入的全部改动"

    prompt = f"""# 基线同步通知（只确认，不执行）

1. 最新基线：分支 `{branch}` @ `{sha}`。
2. 外部已完成的提交（禁止回退、禁止覆盖）：
{commit_lines}
3. 禁止回退的能力：
{prot_lines}
4. 如果账本存在，则在账本第 6 节追加一行：`D<n> 基线更新为 {short_sha}，禁止回退以上能力`。
5. 本次只回复一行：`已确认基线 {short_sha}`。禁止执行任何其他代码、环境或 git 操作。

- 【BASE-01】当前基线为 `{branch}` @ `{sha}`。禁止回退以下能力：{prot_inline}。如果 `.dovahzul/baseline_guard.json` 存在，则每个波次结束运行 `python .dovahzul/baseline_guard.py .dovahzul/baseline_guard.json`，退出码必须为 0。"""
    print(prompt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
