#!/usr/bin/env python3
"""dovahzul validate_skill: self-validation for the dovahzul skill repository.

Checks:
1. SKILL.md frontmatter (name, description <= 1024 chars, valid name charset) and line budget (<= 260 lines).
2. All referenced paths in SKILL.md exist.
3. All Python scripts compile cleanly (py_compile).
4. All prompt examples under examples/ pass scripts/lint_prompt.py with 0 ERRORs.
5. All {{CLAUSE-ID}} references in references/skeletons.md exist in references/clauses.md.
6. SKILL.md metadata.version matches the latest ## <version> heading in CHANGELOG.md.
7. Local relative links in README.md and README.zh-CN.md exist.
8. Unit test suite under tests/ passes.

Exit code: 0 = pass, 1 = fail. Standard library only.
"""
import glob
import os
import py_compile
import re
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse_frontmatter(text):
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not m:
        return None
    fm = {}
    for ln in m.group(1).splitlines():
        if ":" in ln and not ln.startswith(" "):
            k, v = ln.split(":", 1)
            fm[k.strip()] = v.strip().strip('"').strip("'")
        elif ln.strip().startswith("version:"):
            fm["version"] = ln.split(":", 1)[1].strip().strip('"').strip("'")
    return fm


def extract_prompt_blocks(md_text):
    blocks = []
    pat = re.compile(r"<!--\s*dovahzul-prompt(?:\s+level=(L[0-3]))?\s*-->\s*\r?\n```(?:markdown)?\r?\n(.*?)\r?\n```", re.S)
    for m in pat.finditer(md_text):
        blocks.append((m.group(1), m.group(2)))
    return blocks


def main():
    errors = []
    skill_path = os.path.join(ROOT, "SKILL.md")
    if not os.path.isfile(skill_path):
        print("FAIL SKILL.md missing")
        return 1
    with open(skill_path, encoding="utf-8") as f:
        skill = f.read()

    fm = parse_frontmatter(skill)
    if not fm:
        errors.append("SKILL.md missing YAML frontmatter")
    else:
        name = fm.get("name", "")
        desc = fm.get("description", "")
        if not re.match(r"^[a-z0-9][a-z0-9-]{0,62}[a-z0-9]$|^[a-z0-9]$", name):
            errors.append(f"invalid frontmatter name: {name!r}")
        if not desc:
            errors.append("frontmatter description is empty")
        elif len(desc) > 1024:
            errors.append(f"frontmatter description too long: {len(desc)} > 1024")

    line_count = len(skill.splitlines())
    if line_count > 260:
        errors.append(f"SKILL.md too long: {line_count} lines (limit 260)")

    # 2. Check referenced paths in SKILL.md
    for ref in re.findall(r"`((?:references|assets|scripts|examples)/[A-Za-z0-9_./-]+)`", skill):
        full = os.path.join(ROOT, ref.rstrip("/"))
        if not os.path.exists(full):
            errors.append(f"SKILL.md references missing path: {ref}")

    # 3. Compile all python scripts
    py_files = sorted(
        glob.glob(os.path.join(ROOT, "scripts", "*.py"))
        + glob.glob(os.path.join(ROOT, "assets", "executor", "*.py"))
        + glob.glob(os.path.join(ROOT, "tests", "*.py"))
    )
    for pf in py_files:
        try:
            py_compile.compile(pf, doraise=True)
        except py_compile.PyCompileError as e:
            errors.append(f"syntax error in {os.path.relpath(pf, ROOT)}: {e}")

    # 4. Lint all tagged prompt blocks in examples/
    lint_script = os.path.join(ROOT, "scripts", "lint_prompt.py")
    example_files = sorted(glob.glob(os.path.join(ROOT, "examples", "*.md")))
    checked_blocks = 0
    for ef in example_files:
        with open(ef, encoding="utf-8") as f:
            txt = f.read()
        blocks = extract_prompt_blocks(txt)
        if not blocks:
            errors.append(f"{os.path.relpath(ef, ROOT)} has no <!-- dovahzul-prompt --> fenced block")
        for idx, (lv, body) in enumerate(blocks, 1):
            checked_blocks += 1
            cmd = [sys.executable, lint_script, "-"]
            if lv:
                cmd += ["--level", lv]
            p = subprocess.run(cmd, input=body, capture_output=True, text=True, encoding="utf-8")
            if p.returncode == 1:
                errors.append(f"{os.path.relpath(ef, ROOT)} block #{idx} failed lint_prompt:\n{p.stdout.strip()}")

    # 5. Skeletons {{CLAUSE-ID}} integrity
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    try:
        import render_prompt
        clauses = render_prompt.load_clauses()
        skeletons = render_prompt.load_skeletons()
        for sid, info in skeletons.items():
            for cid in re.findall(r"\{\{([A-Z0-9-]+)\}\}", info["body"]):
                if cid not in clauses:
                    errors.append(f"skeleton {sid} references undefined clause {{{{{cid}}}}}")
    except Exception as e:
        errors.append(f"failed to validate skeletons vs clauses: {e}")

    # 6. Version consistency (SKILL.md vs CHANGELOG.md)
    ch_path = os.path.join(ROOT, "CHANGELOG.md")
    if fm and fm.get("version") and os.path.isfile(ch_path):
        with open(ch_path, encoding="utf-8") as f:
            ch_txt = f.read()
        vm = re.search(r"^##\s+([0-9]+\.[0-9]+\.[0-9]+)\b", ch_txt, re.M)
        if not vm:
            errors.append("CHANGELOG.md missing '## x.y.z' version heading")
        elif vm.group(1) != fm["version"]:
            errors.append(f"version mismatch: SKILL.md={fm['version']} vs CHANGELOG.md={vm.group(1)}")

    # 7. Local relative links in READMEs
    for rname in ("README.md", "README.zh-CN.md"):
        rp = os.path.join(ROOT, rname)
        if not os.path.isfile(rp):
            errors.append(f"missing {rname}")
            continue
        with open(rp, encoding="utf-8") as f:
            rtxt = f.read()
        for link in re.findall(r"\]\(([^)#\s]+)\)", rtxt):
            if link.startswith(("http://", "https://", "mailto:")):
                continue
            target = os.path.join(ROOT, link.rstrip("/"))
            if not os.path.exists(target):
                errors.append(f"{rname} links to missing path: {link}")
        for src in re.findall(r'src="([^"]+)"', rtxt):
            if not src.startswith(("http://", "https://")):
                if not os.path.exists(os.path.join(ROOT, src)):
                    errors.append(f"{rname} img src missing: {src}")

    # 8. Run unittest suite
    if os.path.isdir(os.path.join(ROOT, "tests")):
        up = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if up.returncode != 0:
            errors.append(f"unittest failed:\n{up.stdout}\n{up.stderr}")

    if errors:
        for e in errors:
            print(f"FAIL {e}")
        print(f"VALIDATE FAILED ({len(errors)} error(s))")
        return 1

    print(
        f"PASS SKILL.md ({line_count} lines), {len(py_files)} python files compiled, "
        f"{checked_blocks} example prompt(s) lint-clean, skeletons & links verified, unittest passed"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
