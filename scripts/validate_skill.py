#!/usr/bin/env python3
"""dovahzul validate_skill: self-validation for the dovahzul skill repository.

Checks:
1. SKILL.md frontmatter (name, description <= 1024 chars, valid name charset) and line budget (<= 260 lines).
2. All referenced files in SKILL.md exist.
3. All scripts compile cleanly (py_compile).
4. All prompt examples under examples/ pass scripts/lint_prompt.py with 0 ERRORs.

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
    return fm


def extract_prompt_blocks(md_text):
    """Extract markdown blocks marked with <!-- dovahzul-prompt level=L2 --> before a ```markdown fence."""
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

    # Check referenced paths in SKILL.md
    for ref in re.findall(r"`((?:references|assets|scripts|examples)/[A-Za-z0-9_./-]+)`", skill):
        full = os.path.join(ROOT, ref.rstrip("/"))
        if not os.path.exists(full):
            errors.append(f"SKILL.md references missing path: {ref}")

    # Compile all python scripts
    py_files = sorted(glob.glob(os.path.join(ROOT, "scripts", "*.py"))
                      + glob.glob(os.path.join(ROOT, "assets", "executor", "*.py")))
    for pf in py_files:
        try:
            py_compile.compile(pf, doraise=True)
        except py_compile.PyCompileError as e:
            errors.append(f"syntax error in {os.path.relpath(pf, ROOT)}: {e}")

    # Lint all tagged prompt blocks in examples/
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

    if errors:
        for e in errors:
            print(f"FAIL {e}")
        print(f"VALIDATE FAILED ({len(errors)} error(s))")
        return 1

    print(f"PASS SKILL.md ({line_count} lines), {len(py_files)} python scripts compiled, "
          f"{checked_blocks} example prompt(s) lint-clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
