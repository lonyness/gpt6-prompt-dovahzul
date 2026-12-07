#!/usr/bin/env python3
"""dovahzul render_prompt: deterministically expand a skeleton with verbatim clauses.

Usage:
  python scripts/render_prompt.py --skeleton A [--var 账本路径=.dovahzul/TASK_LEDGER.md ...] [--out draft.md]
  python scripts/render_prompt.py --list

Exit codes: 0 = ok, 1 = error (unknown skeleton or undefined clause).
Standard library only.
"""
import argparse
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLAUSES_PATH = os.path.join(SKILL_ROOT, "references", "clauses.md")
SKELETONS_PATH = os.path.join(SKILL_ROOT, "references", "skeletons.md")


def load_clauses(path=CLAUSES_PATH):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    clauses = {}
    sec_re = re.compile(r"^###\s+([A-Z]+-[A-Z0-9-]+).*?\r?\n```(?:markdown)?\r?\n(.*?)\r?\n```", re.M | re.S)
    for m in sec_re.finditer(text):
        cid = m.group(1).strip()
        body = m.group(2).strip()
        clauses[cid] = body
        if cid == "GIT-01":
            for ln in body.splitlines():
                gm = re.match(r"^\s*-\s*【(GIT-01-[ABC])】", ln)
                if gm:
                    clauses[gm.group(1)] = ln.strip()
    return clauses


def load_skeletons(path=SKELETONS_PATH):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    skeletons = {}
    parts = re.split(r"^##\s+([A-M])\s+·\s+([^\r\n]+)", text, flags=re.M)
    for idx in range(1, len(parts), 3):
        sid = parts[idx].strip()
        title = parts[idx + 1].strip()
        chunk = parts[idx + 2]
        fm = re.search(r"```(?:markdown)?\r?\n(.*?)\r?\n```", chunk, re.S)
        body = fm.group(1).strip() if fm else chunk.strip()
        skeletons[sid] = {"title": title, "body": body, "has_fence": bool(fm)}
    return skeletons


def render(sid, vars_dict=None):
    clauses = load_clauses()
    skeletons = load_skeletons()
    if sid not in skeletons:
        raise KeyError(f"unknown skeleton '{sid}', available: {sorted(skeletons)}")
    body = skeletons[sid]["body"]
    missing = []

    def repl(m):
        cid = m.group(1)
        if cid not in clauses:
            missing.append(cid)
            return m.group(0)
        return clauses[cid]

    out = re.sub(r"\{\{([A-Z0-9-]+)\}\}", repl, body)
    if missing:
        raise ValueError(f"undefined clause(s): {sorted(set(missing))}")
    for k, v in (vars_dict or {}).items():
        out = out.replace(f"<{k}>", v)
    leftover = sorted(set(re.findall(r"<([^<>\n]{1,40})>", out)))
    return out, leftover


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skeleton", "-s", help="Skeleton ID (A-M)")
    ap.add_argument("--var", action="append", default=[], help="Substitute <key>=value")
    ap.add_argument("--out", default="", help="Write output to file instead of stdout")
    ap.add_argument("--list", action="store_true", help="List available skeletons and clauses")
    a = ap.parse_args()

    if a.list:
        sks = load_skeletons()
        cls = load_clauses()
        print("SKELETONS:")
        for k in sorted(sks):
            print(f"  {k}: {sks[k]['title']}")
        print(f"CLAUSES ({len(cls)}): {', '.join(sorted(cls))}")
        return 0

    if not a.skeleton:
        ap.error("--skeleton or --list is required")

    vars_dict = {}
    for item in a.var:
        if "=" not in item:
            print(f"ERROR invalid --var '{item}' (expected key=value)", file=sys.stderr)
            return 1
        k, v = item.split("=", 1)
        vars_dict[k.strip()] = v

    try:
        rendered, leftover = render(a.skeleton.upper(), vars_dict)
    except (KeyError, ValueError) as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 1

    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(rendered + "\n")
        print(f"WROTE {a.out}", file=sys.stderr)
    else:
        print(rendered)

    if leftover:
        print(f"PLACEHOLDERS ({len(leftover)}): {', '.join('<' + x + '>' for x in leftover)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
