#!/usr/bin/env python3
"""dovahzul lint_prompt: mechanical self-check for Codex-dialect prompts.

Usage:
  python scripts/lint_prompt.py PROMPT_FILE [--level L0|L1|L2|L3] [--json]
  python scripts/lint_prompt.py - < prompt.md

Exit codes: 0 = clean, 1 = ERROR present, 2 = WARN only.
Standard library only.
"""
import argparse
import json
import re
import sys

for _s in (sys.stdin, sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Placeholders that are intentional output templates for the executor (allowed to remain).
ALLOWED_PLACEHOLDERS = {
    "项ID", "PHASE", "已完成数", "总数", "阻塞数", "短哈希", "提交短哈希", "提交标题", "NEXT 行原文",
    "一句话说明", "文件数", "n", "m", "退出码", "摘要",
    "本文件路径", "值",
}
LINE_EXEMPT_TOKENS = {
    "命令": ("→ <退出码>", "→ `<退出码>`", "`<命令>` →", "REPORT-01"),
    "描述": ("提交信息包含前后数值", "DONE <项ID>"),
    "基线": ("提交信息包含前后数值",),
    "结果": ("提交信息包含前后数值",),
}
EN_PLACEHOLDER_RE = re.compile(
    r"<(your\s+[^<>\n]{1,35}|path|command|cmd|file|branch|sha|url|repo|target|module|name|id|threshold|env_var)>",
    re.I,
)
EN_VAGUE_RE = re.compile(
    r"\b(appropriately|as needed|properly|somehow|etc\.|if necessary|as appropriate|relevant tests|some tests)\b",
    re.I,
)
EN_STRONG_RE = re.compile(r"\b(NEVER|ALWAYS|CRITICAL|EXTREMELY IMPORTANT|MUST ALWAYS)\b")
VAGUE = ["适当", "合理地", "尽量", "尽可能", "相关的", "一些", "优化一下", "看看", "看一下", "差不多",
         "必要时", "酌情", "视情况", "大概", "之类", "某些", "若干", "随便", "弄一下", "搞一下", "处理一下",
         "完善一下", "补补", "等等", "啥的", "什么的"]
PRONOUNS = ["它们", "它", "上述", "上面的", "前面提到", "如上", "这个", "那个", "这些", "那些", "此处", "前者", "后者"]
NONCANON = ["严禁", "切勿", "绝不", "千万不要", "千万别", "一定要", "绝对不", "不得不"]
STRONG = ["绝对", "铁律", "最高红线", "！！", "!!", "极其重要", "非常重要", "CRITICAL", "IMPORTANT"]
SECRETS = [
    (r"AKIA[0-9A-Z]{16}", "AWS access key"),
    (r"gh[pousr]_[A-Za-z0-9]{30,}", "GitHub token"),
    (r"sk-[A-Za-z0-9_-]{20,}", "API secret key"),
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "private key"),
    (r"xox[baprs]-[A-Za-z0-9-]{10,}", "Slack token"),
    (r"(?i)(password|passwd|pwd|密码|口令)\s*[:=：]\s*[^\s`<{]{4,}", "inline password"),
    (r"(?i)://[^/\s:@]+:[^/\s@]{3,}@", "credential in URL"),
]
CMD_HINT = re.compile(
    r"`[^`\n]*(?:\b(?:cargo|npm|pnpm|yarn|bun|npx|pytest|python|python3|py|uv|uvx|pip|poetry|go|make|just|git|"
    r"mvn|gradle|\./gradlew|\./mvnw|dotnet|ruff|black|mypy|tsc|eslint|docker|bash|sh|node|deno|cmake|ctest|"
    r"flutter|swift|bundle|rspec|php|composer|phpunit|zig|mix|bazel|nx|turbo)\b|"
    r"(?:^|[\s`])(?:\./|scripts/|bin/|tools/)[^\s`]+)[^`\n]*`"
)
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")


def strip_code(line):
    line = re.sub(r"`[^`]*`", "``", line)
    return re.sub(r"「[^」]*」", "「」", line)


def has_token(text, *keys):
    for k in keys:
        if re.match(r"^[A-Z0-9-]+$", k):
            if re.search(rf"(?<![A-Z0-9-]){re.escape(k)}(?![A-Z0-9-])", text):
                return True
        elif k in text:
            return True
    return False


def lint(text, level=None):
    lines = text.splitlines()
    findings = []

    def f(sev, code, msg, ln=None):
        findings.append({"sev": sev, "code": code, "line": ln, "msg": msg})

    items = re.findall(r"^\s*- \[[ ~xX!]\] W\d+", text, re.M)
    if level is None:
        level = "L2" if ("CMP-01" in text or len(items) >= 3) else ("L1" if len(lines) > 12 else "L0")
    lv = int(level[1])

    has = lambda *keys: has_token(text, *keys)
    readonly = has("RO-01", "DIAG-01")
    implementing = has("GIT-01-A", "REPRO-01", "SCOPE-01") or len(items) > 0

    cjk_count = len(re.findall(r"[\u4e00-\u9fff]", text))
    word_count = len(re.findall(r"[A-Za-z0-9_]+", text))
    is_english = word_count > cjk_count * 2

    # ---------- ERROR ----------
    for i, ln in enumerate(lines, 1):
        for m in re.finditer(r"\{\{[^}]+\}\}", ln):
            f("ERROR", "E01", f"未展开的条款/模板标记 {m.group(0)}", i)
        for m in re.finditer(r"<([^<>\n]{1,40})>", ln):
            inner = m.group(1).strip()
            if re.search(r"[\u4e00-\u9fff]", inner) and inner not in ALLOWED_PLACEHOLDERS \
                    and not inner.startswith("项ID"):
                exempt_hints = LINE_EXEMPT_TOKENS.get(inner, ())
                if not any(h in ln for h in exempt_hints):
                    f("ERROR", "E02", f"残留占位符 <{inner}>（替换为真实值或 TODO(user)）", i)
        if is_english:
            for m in EN_PLACEHOLDER_RE.finditer(ln):
                f("ERROR", "E02", f"Leftover English placeholder <{m.group(1)}> (replace with real value or TODO(user))", i)
        for pat, name in SECRETS:
            if re.search(pat, ln):
                f("ERROR", "E05", f"疑似泄露凭据：{name}", i)

    if lv >= 2:
        if not has("CMP-01", "压缩恢复协议"):
            f("ERROR", "E03", "L2+ 缺少压缩恢复协议【CMP-01】")
        else:
            heads = [(i, l) for i, l in enumerate(lines, 1) if re.match(r"^##\s", l)]
            if heads and "CMP-01" not in heads[0][1] and "压缩恢复" not in heads[0][1]:
                f("ERROR", "E03", f"L2+ 第一个二级标题必须是压缩恢复协议，当前为：{heads[0][1].strip()}", heads[0][0])
        if not re.search(r"`[^`]*TASK_LEDGER[^`]*`|账本\s*`[^`]+`", text):
            f("ERROR", "E03", "L2+ 未写明账本路径（反引号包裹）")
        if not readonly and not has("MODE-AUTO", "MODE-GATED", "执行模式"):
            f("ERROR", "E07", "L2+ 未声明执行模式 AUTO / GATED【律 4】")
    if lv >= 1 and not CMD_HINT.search(text) and not has("TODO(user)"):
        f("ERROR", "E04", "没有任何可执行的验证命令（反引号包裹的真实命令）")

    # conflicts
    def conflict(cond, msg):
        if cond:
            f("ERROR", "E06", "规则冲突：" + msg)
    conflict(has("RO-01") and has("GIT-01-A"), "RO-01 只读 与 GIT-01-A 每项提交 同时出现")
    conflict(has("DIAG-01") and has("GIT-01-A", "REPRO-01"), "DIAG-01 只诊断 与 提交/写复现测试 同时出现")
    conflict(has("MODE-AUTO") and has("MODE-GATED"), "MODE-AUTO 与 MODE-GATED 同时出现")
    conflict(has("MODE-AUTO") and re.search(r"(?<!禁止)(?<!不得)(?<!不要)(?<!禁止停在计划阶段)(等待|等我|向我|请我)(用户)?确认|wait for (my )?confirmation", text) is not None
             and not has("MODE-GATED"), "MODE-AUTO 与「等待确认」同时出现（需要闸门请用 MODE-GATED）")
    conflict(re.search(r"(禁止|不得|严禁|不要)(重测|重新测试|重跑测试)", text) is not None and "全量" in text
             and "REG-01" not in text, "「禁止重测」与「全量测试」同时出现，但没有【REG-01】两层回归说明")
    conflict(re.search(r"(禁止|不得|不要)(询问|提问|问我)", text) is not None
             and re.search(r"请(先)?(向我)?确认|问我是否", text) is not None, "「禁止询问」与「请确认」同时出现")
    git_modes = set(re.findall(r"^\s*-\s*【GIT-01-([ABC])】", text, re.M))
    conflict(len(git_modes) > 1, "GIT-01 提交策略选择了多个")
    conflict(bool(git_modes & {"B", "C"}) and re.search(r"^\s*\d+\.\d*\s+提交代码", text, re.M) is not None,
             "CMP-01 硬编码「提交代码」与 GIT-01-B/C 禁止提交冲突")

    # ---------- WARN ----------
    in_fence = False
    for i, raw in enumerate(lines, 1):
        if raw.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        ln = strip_code(raw)
        for w in VAGUE:
            if w in ln:
                f("WARN", "W01", f"模糊词「{w}」：改为具体数字/路径/命令【D3】", i)
        if is_english:
            for m in EN_VAGUE_RE.finditer(ln):
                f("WARN", "W01", f"Vague English phrase '{m.group(0)}': replace with exact number/path/command [D3]", i)
        for w in PRONOUNS:
            if w in ln:
                f("WARN", "W02", f"代词/指代「{w}」：写出全名【D2】", i)
                break
        for w in NONCANON:
            if w in ln:
                f("WARN", "W03", f"非标准约束词「{w}」：统一为 必须/禁止/允许【D7】", i)
        if re.search(r"(?<![任服业事职义财税法政公])务必", ln):
            f("WARN", "W03", "非标准约束词「务必」：统一为 必须/禁止/允许【D7】", i)
        if len(ln) > 160 and not ln.lstrip().startswith("|"):
            f("WARN", "W04", f"行过长（{len(ln)} 字符），拆成多条编号短句【D1】", i)
        if len(re.findall(r"然后|并且|同时|顺便|再把|接着", ln)) >= 2:
            f("WARN", "W04", "一行包含多个动作，拆成多行【D1】", i)
        if re.search(r"[，、,]\s*(等|等等|etc\.?)\s*[。；;）)]?\s*$|[^平相均对]等(接口|文件|模块|功能)", ln):
            f("WARN", "W08", "枚举未闭合（以「等」结尾）：列全并写「不处理其他」【D8】", i)
        if EMOJI.search(ln):
            f("WARN", "W05", "包含表情符号【D10】", i)

    strong = sum(text.count(w) for w in STRONG) + (len(EN_STRONG_RE.findall(text)) if is_english else 0)
    if strong > 5:
        f("WARN", "W03", f"强调词出现 {strong} 次（>5），会导致过度执行；按强度分级改写")
    if implementing and not readonly:
        if "TEST-01" not in text:
            f("WARN", "W06", "实现/修复类提示词缺少防作弊【TEST-01】")
        if "STOP-01" not in text:
            f("WARN", "W06", "实现/修复类提示词缺少熔断【STOP-01】")
        if "明确不做" not in text and lv >= 1:
            f("WARN", "W07", "缺少「明确不做」清单，Codex 会做顺手的事")
    if lv >= 2:
        if not has("PRI-01", "优先级"):
            f("WARN", "W09", "L2+ 缺少优先级【PRI-01】")
        if "CMP-03" not in text:
            f("WARN", "W10", "L2+ 缺少对话输出精简【CMP-03】，压缩会更频繁")
        if not has("REPORT-01"):
            f("WARN", "W12", "L2+ 缺少最终汇报格式【REPORT-01】")
    todos = [i for i, l in enumerate(lines, 1) if "TODO(user)" in l]
    if todos:
        f("WARN", "W11", f"存在 {len(todos)} 处 TODO(user)，交付时必须列入「待用户填写项」，行：{todos[:10]}")

    cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
    words = len(re.findall(r"[A-Za-z0-9_]+", text))
    stats = {"level": level, "lines": len(lines), "chars": len(text), "approx_tokens": int(cjk * 1.0 + words * 1.3),
             "task_items": len(items)}
    return findings, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--level", choices=["L0", "L1", "L2", "L3"])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
    findings, stats = lint(text, a.level)
    errs = [x for x in findings if x["sev"] == "ERROR"]
    warns = [x for x in findings if x["sev"] == "WARN"]
    if a.json:
        print(json.dumps({"stats": stats, "findings": findings}, ensure_ascii=False, indent=2))
    else:
        for x in findings:
            loc = f"L{x['line']}" if x["line"] else "--"
            print(f"{x['sev']:5} {x['code']} {loc:>5}  {x['msg']}")
        print(f"SUMMARY level={stats['level']} errors={len(errs)} warnings={len(warns)} "
              f"lines={stats['lines']} approx_tokens={stats['approx_tokens']} items={stats['task_items']}")
    return 1 if errs else (2 if warns else 0)


if __name__ == "__main__":
    sys.exit(main())
