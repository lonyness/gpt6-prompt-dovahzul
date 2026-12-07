#!/usr/bin/env python3
"""dovahzul probe_repo: collect REAL anchors (commands, rule files, git state) so prompts never invent commands.

Usage:
  python scripts/probe_repo.py [REPO_PATH] [--json]

Standard library only. Read-only: never modifies the target repository.
"""
import argparse
import glob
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
        return p.stdout.strip() if p.returncode == 0 else None
    except FileNotFoundError:
        return None


def read(path, limit=400_000):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(limit)
    except OSError:
        return None


def add(cmds, kind, cmd, source):
    if not any(c["cmd"] == cmd for c in cmds[kind]):
        cmds[kind].append({"cmd": cmd, "source": source})


def probe(root):
    r = {"root": os.path.abspath(root), "stacks": [], "commands": {k: [] for k in
         ("format", "lint", "typecheck", "test", "build")}, "make_targets": [], "ci_run_lines": [],
         "rule_files": {}, "monorepo": [], "git": {}, "dovahzul": {}}
    cmds = r["commands"]
    j = lambda *p: os.path.join(root, *p)

    # Node
    pkg_txt = read(j("package.json"))
    if pkg_txt:
        r["stacks"].append("node")
        pm = "npm"
        for lock, name in (("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"), ("bun.lockb", "bun"), ("bun.lock", "bun")):
            if os.path.exists(j(lock)):
                pm = name
        try:
            scripts = json.loads(pkg_txt).get("scripts", {}) or {}
        except ValueError:
            scripts = {}
        runner = "npm run" if pm == "npm" else pm
        mapping = {"format": ("format:check", "fmt:check", "prettier:check", "format"),
                   "lint": ("lint",), "typecheck": ("typecheck", "type-check", "tsc", "check-types"),
                   "test": ("test", "test:unit", "test:ci"), "build": ("build",)}
        for kind, names in mapping.items():
            for n in names:
                if n in scripts:
                    add(cmds, kind, f"{runner} {n}", f"package.json scripts.{n} = {scripts[n]}")
        if os.path.exists(j("pnpm-workspace.yaml")) or '"workspaces"' in pkg_txt:
            r["monorepo"].append("node workspaces")
        if os.path.exists(j("turbo.json")):
            r["monorepo"].append("turborepo")

    # Rust
    cargo = read(j("Cargo.toml"))
    if cargo:
        r["stacks"].append("rust")
        ws = "[workspace]" in cargo
        flag = " --workspace" if ws else ""
        add(cmds, "format", "cargo fmt --all -- --check", "Cargo.toml")
        add(cmds, "lint", f"cargo clippy{flag} --all-targets -- -D warnings", "Cargo.toml")
        add(cmds, "test", f"cargo test{flag}", "Cargo.toml")
        add(cmds, "build", f"cargo build{flag}", "Cargo.toml")
        if ws:
            m = re.search(r"members\s*=\s*\[(.*?)\]", cargo, re.S)
            r["monorepo"].append("cargo workspace: " + (re.sub(r"\s+", " ", m.group(1)).strip() if m else "?"))

    # Python
    py = read(j("pyproject.toml")) or ""
    if py or os.path.exists(j("setup.py")) or os.path.exists(j("requirements.txt")):
        r["stacks"].append("python")
        allcfg = py + (read(j("requirements-dev.txt")) or "") + (read(j("setup.cfg")) or "")
        pre = "uv run " if os.path.exists(j("uv.lock")) else ("poetry run " if "[tool.poetry]" in py else "")
        if "ruff" in allcfg:
            add(cmds, "format", f"{pre}ruff format --check .", "ruff referenced in config")
            add(cmds, "lint", f"{pre}ruff check .", "ruff referenced in config")
        elif "black" in allcfg:
            add(cmds, "format", f"{pre}black --check .", "black referenced in config")
        if "mypy" in allcfg:
            add(cmds, "typecheck", f"{pre}mypy .", "mypy referenced in config")
        if "pytest" in allcfg or os.path.isdir(j("tests")):
            add(cmds, "test", f"{pre}pytest", "pytest referenced or tests/ exists")

    # Go
    if os.path.exists(j("go.mod")):
        r["stacks"].append("go")
        add(cmds, "format", 'test -z "$(gofmt -l .)"', "go.mod (exits non-zero if unformatted)")
        add(cmds, "lint", "go vet ./...", "go.mod")
        add(cmds, "test", "go test ./...", "go.mod")
        add(cmds, "build", "go build ./...", "go.mod")

    # Java / Kotlin / .NET (minimal)
    if os.path.exists(j("gradlew")) or os.path.exists(j("build.gradle")) or os.path.exists(j("build.gradle.kts")):
        r["stacks"].append("gradle")
        g = "./gradlew" if os.path.exists(j("gradlew")) else "gradle"
        add(cmds, "test", f"{g} test", "gradle")
        add(cmds, "build", f"{g} build", "gradle")
    if os.path.exists(j("pom.xml")):
        r["stacks"].append("maven")
        add(cmds, "test", "mvn -q test", "pom.xml")
    if glob.glob(j("*.sln")) or glob.glob(j("*.csproj")):
        r["stacks"].append("dotnet")
        add(cmds, "format", "dotnet format --verify-no-changes", "*.sln/*.csproj")
        add(cmds, "test", "dotnet test", "*.sln/*.csproj")

    # Monorepo 1st-level subproject probe when root has no detected stack
    if not r["stacks"]:
        skip_dirs = {".git", "node_modules", "target", "dist", "build", "venv", ".venv", "__pycache__"}
        try:
            entries = sorted(os.listdir(root))
        except OSError:
            entries = []
        for name in entries:
            if name in skip_dirs or name.startswith("."):
                continue
            sub = j(name)
            if not os.path.isdir(sub):
                continue
            found = []
            for marker, stack in (("package.json", "node"), ("Cargo.toml", "rust"),
                                  ("pyproject.toml", "python"), ("go.mod", "go")):
                if os.path.exists(os.path.join(sub, marker)):
                    found.append(stack)
            if found:
                r["monorepo"].append(f"subproject: {name}/ ({', '.join(found)})")

    # Make / just
    for fname in ("Makefile", "makefile", "justfile", "Justfile"):
        txt = read(j(fname))
        if txt:
            tool = "make" if "ake" in fname else "just"
            for t in re.findall(r"^([A-Za-z0-9_.-]+)\s*:(?!=)", txt, re.M):
                if t.startswith(".") or t in r["make_targets"]:
                    continue
                r["make_targets"].append(f"{tool} {t}")
                low = t.lower()
                for kind, keys in (("format", ("fmt", "format")), ("lint", ("lint", "clippy", "vet")),
                                   ("test", ("test",)), ("build", ("build",)), ("typecheck", ("typecheck", "check"))):
                    if any(low == k or low.startswith(k + "-") or low.startswith(k + "_") for k in keys):
                        add(cmds, kind, f"{tool} {t}", fname)

    # CI run lines (what really runs)
    for wf in sorted(glob.glob(j(".github", "workflows", "*.y*ml"))):
        txt = read(wf) or ""
        lines = txt.splitlines()
        for i, ln in enumerate(lines):
            m = re.match(r"^(\s*)-?\s*run:\s*(.*)$", ln)
            if not m:
                continue
            val = m.group(2).strip()
            if val in ("|", ">", "|-", ">-"):
                ind = None
                for nxt in lines[i + 1:]:
                    if not nxt.strip():
                        continue
                    cur = len(nxt) - len(nxt.lstrip())
                    if ind is None:
                        ind = cur
                    if cur < ind:
                        break
                    r["ci_run_lines"].append({"file": os.path.relpath(wf, root), "cmd": nxt.strip()})
            elif val:
                r["ci_run_lines"].append({"file": os.path.relpath(wf, root), "cmd": val})
    r["ci_run_lines"] = r["ci_run_lines"][:60]

    # Rule files
    for name in ("AGENTS.md", "CLAUDE.md", "GROK.md", "GEMINI.md"):
        p = j(name)
        if os.path.isfile(p):
            txt = read(p) or ""
            r["rule_files"][name] = {"lines": txt.count("\n") + 1,
                                     "has_ledger_hook": "TASK_LEDGER" in txt}
    nested = [os.path.relpath(p, root) for p in glob.glob(j("**", "AGENTS.md"), recursive=True)
              if os.path.dirname(os.path.abspath(p)) != os.path.abspath(root) and "node_modules" not in p]
    if nested:
        r["rule_files"]["nested AGENTS.md"] = nested[:20]
    if os.path.isdir(j(".grok")):
        r["rule_files"][".grok"] = sorted(os.listdir(j(".grok")))[:20]

    # Git
    if git(["rev-parse", "--is-inside-work-tree"], root) == "true":
        status = git(["status", "--porcelain"], root) or ""
        r["git"] = {
            "branch": git(["rev-parse", "--abbrev-ref", "HEAD"], root),
            "head": git(["rev-parse", "HEAD"], root),
            "dirty_files": len([l for l in status.splitlines() if l.strip()]),
            "recent": (git(["log", "--oneline", "-8"], root) or "").splitlines(),
            "remote": git(["remote", "get-url", "origin"], root),
        }

    # Existing dovahzul state
    led = j(".dovahzul", "TASK_LEDGER.md")
    if os.path.isfile(led):
        txt = read(led) or ""
        ph = re.search(r"^PHASE:\s*(\S+)", txt, re.M)
        cu = re.search(r"^CURRENT:\s*(\S+)", txt, re.M)
        r["dovahzul"]["ledger"] = {"phase": ph.group(1) if ph else None, "current": cu.group(1) if cu else None}
    r["dovahzul"]["tools_installed"] = os.path.isfile(j(".dovahzul", "ledger_check.py"))
    return r


def to_md(r):
    out = [f"# probe_repo · {r['root']}", ""]
    out.append(f"- stacks: {', '.join(r['stacks']) or 'unknown'}")
    if r["monorepo"]:
        out.append(f"- monorepo: {'; '.join(r['monorepo'])}")
    g = r["git"]
    if g:
        out.append(f"- git: `{g.get('branch')}` @ `{g.get('head')}` · dirty files: {g.get('dirty_files')}")
    out += ["", "## 候选命令（来源可追溯；CI 中实际出现的优先）"]
    ci = " ".join(c["cmd"] for c in r["ci_run_lines"])
    for kind, lst in r["commands"].items():
        if not lst:
            out.append(f"- {kind}: TODO(user)")
            continue
        for c in lst:
            mark = " ✔CI" if c["cmd"] in ci else ""
            out.append(f"- {kind}: `{c['cmd']}`{mark}  ← {c['source']}")
    if r["make_targets"]:
        out.append(f"- make/just targets: {', '.join(r['make_targets'][:30])}")
    if r["ci_run_lines"]:
        out += ["", "## CI 实际运行的命令"]
        out += [f"- `{c['cmd']}`  ({c['file']})" for c in r["ci_run_lines"][:30]]
    out += ["", "## 规则文件"]
    if r["rule_files"]:
        for k, v in r["rule_files"].items():
            out.append(f"- {k}: {v}")
    else:
        out.append("- 无 AGENTS.md / CLAUDE.md（建议使用骨架 L 生成）")
    out += ["", "## 龙语者状态", f"- {r['dovahzul'] or '未初始化'}"]
    if g.get("recent"):
        out += ["", "## 最近提交"] + [f"- {l}" for l in g["recent"]]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not os.path.isdir(a.repo):
        print(f"ERROR not a directory: {a.repo}")
        return 1
    r = probe(a.repo)
    print(json.dumps(r, ensure_ascii=False, indent=2) if a.json else to_md(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
