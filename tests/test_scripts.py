#!/usr/bin/env python3
"""End-to-end CLI tests for dovahzul authoring and executor scripts (stdlib unittest only)."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
LEDGER_CHECK = os.path.join(ROOT, "assets", "executor", "ledger_check.py")
BASELINE_GUARD = os.path.join(ROOT, "assets", "executor", "baseline_guard.py")
LINT_PROMPT = os.path.join(ROOT, "scripts", "lint_prompt.py")
INIT_LEDGER = os.path.join(ROOT, "scripts", "init_ledger.py")
RENDER_PROMPT = os.path.join(ROOT, "scripts", "render_prompt.py")
PROBE_REPO = os.path.join(ROOT, "scripts", "probe_repo.py")
BASELINE_SNAP = os.path.join(ROOT, "scripts", "baseline_snapshot.py")


def run_cli(script, args=(), cwd=None, stdin_text=None):
    p = subprocess.run(
        [PY, script, *args],
        cwd=cwd,
        input=stdin_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return p.returncode, p.stdout, p.stderr


def git_run(repo, *args):
    p = subprocess.run(
        ["git", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if p.returncode != 0:
        raise RuntimeError(f"git {args} failed: {p.stderr}")
    return p.stdout.strip()


def make_git_repo(parent, name="repo"):
    repo = os.path.join(parent, name)
    os.makedirs(repo, exist_ok=True)
    git_run(repo, "init", "-q")
    git_run(repo, "config", "user.email", "test@example.com")
    git_run(repo, "config", "user.name", "Test")
    with open(os.path.join(repo, "app.rs"), "w", encoding="utf-8") as f:
        f.write("pub fn keep_me() {}\n")
    git_run(repo, "add", "app.rs")
    git_run(repo, "commit", "-qm", "[W0] init")
    return repo


class TestLedgerCheck(unittest.TestCase):
    def test_01_normal_ledger_returns_zero_and_resume_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_git_repo(tmp)
            os.makedirs(os.path.join(repo, ".dovahzul"), exist_ok=True)
            ledger = os.path.join(repo, ".dovahzul", "TASK_LEDGER.md")
            with open(ledger, "w", encoding="utf-8") as f:
                f.write(
                    "PHASE: EXECUTING\nCURRENT: W1.1\nNEXT: Run test\nUPDATED: 2026-12-07\n"
                    "COMMIT_PREFIX: [<项ID>]\n- [ ] W1.1 first task\n- [ ] W1.2 second task\n"
                )
            code, out, _ = run_cli(LEDGER_CHECK, [ledger], cwd=repo)
            self.assertEqual(code, 0, out)
            self.assertIn("RESUME PHASE=EXECUTING CURRENT=W1.1", out)
            self.assertIn("DONE=0/2 BLOCKED=0", out)
            self.assertIn("LAST_COMMIT=", out)
            self.assertIn("NEXT=Run test", out)

    def test_02_done_without_commit_errors_and_fix_resets(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_git_repo(tmp)
            os.makedirs(os.path.join(repo, ".dovahzul"), exist_ok=True)
            ledger = os.path.join(repo, ".dovahzul", "TASK_LEDGER.md")
            with open(ledger, "w", encoding="utf-8") as f:
                f.write(
                    "PHASE: EXECUTING\nCURRENT: W1.2\nNEXT: step 2\nUPDATED: 2026-12-07\n"
                    "- [x] W1.1 fake done\n- [ ] W1.2 real todo\n"
                )
            code, out, _ = run_cli(LEDGER_CHECK, [ledger], cwd=repo)
            self.assertEqual(code, 1, out)
            self.assertIn("W1.1 marked [x] but no active commit", out)

            code2, out2, _ = run_cli(LEDGER_CHECK, [ledger, "--fix"], cwd=repo)
            self.assertEqual(code2, 0, out2)
            self.assertIn("CURRENT=W1.1", out2)
            with open(ledger, encoding="utf-8") as f:
                txt = f.read()
            self.assertIn("- [ ] W1.1 fake done", txt)

    def test_03_fatal_errors_return_one_even_with_fix(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_git_repo(tmp)
            os.makedirs(os.path.join(repo, ".dovahzul"), exist_ok=True)
            ledger = os.path.join(repo, ".dovahzul", "TASK_LEDGER.md")
            with open(ledger, "w", encoding="utf-8") as f:
                f.write("PHASE: INVALID_PHASE\nNEXT: x\n- [ ] W1.1 a\n- [ ] W1.1 dup\n")
            code, out, _ = run_cli(LEDGER_CHECK, [ledger, "--fix"], cwd=repo)
            self.assertEqual(code, 1, out)
            self.assertIn("invalid PHASE", out)
            self.assertIn("duplicate item ids", out)

    def test_04_git_revert_cancels_commit_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_git_repo(tmp)
            with open(os.path.join(repo, "app.rs"), "a", encoding="utf-8") as f:
                f.write("pub fn feat() {}\n")
            git_run(repo, "commit", "-qam", "[W1.1] add feat")
            git_run(repo, "revert", "--no-edit", "HEAD")

            os.makedirs(os.path.join(repo, ".dovahzul"), exist_ok=True)
            ledger = os.path.join(repo, ".dovahzul", "TASK_LEDGER.md")
            with open(ledger, "w", encoding="utf-8") as f:
                f.write(
                    "PHASE: EXECUTING\nCURRENT: W1.2\nNEXT: next\nUPDATED: 2026-12-07\n"
                    "- [x] W1.1 add feat\n- [ ] W1.2 next\n"
                )
            code, out, _ = run_cli(LEDGER_CHECK, [ledger], cwd=repo)
            self.assertEqual(code, 1, out)
            self.assertIn("W1.1 marked [x] but no active commit", out)

    def test_05_commit_prefix_isolates_multi_agent_ledgers(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_git_repo(tmp)
            with open(os.path.join(repo, "app.rs"), "a", encoding="utf-8") as f:
                f.write("pub fn agent_a() {}\n")
            git_run(repo, "commit", "-qam", "[agentA:W1.1] agent A work")

            os.makedirs(os.path.join(repo, ".dovahzul"), exist_ok=True)
            ledger_b = os.path.join(repo, ".dovahzul", "TASK_LEDGER.agentB.md")
            with open(ledger_b, "w", encoding="utf-8") as f:
                f.write(
                    "PHASE: EXECUTING\nCURRENT: W1.2\nNEXT: next\nUPDATED: 2026-12-07\n"
                    "COMMIT_PREFIX: [agentB:<项ID>]\n"
                    "- [x] W1.1 agent B not committed yet\n- [ ] W1.2 next\n"
                )
            code, out, _ = run_cli(LEDGER_CHECK, [ledger_b], cwd=repo)
            self.assertEqual(code, 1, out)
            self.assertIn("W1.1 marked [x] but no active commit", out)

    def test_06_all_done_fix_advances_phase_to_verifying(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_git_repo(tmp)
            with open(os.path.join(repo, "app.rs"), "a", encoding="utf-8") as f:
                f.write("pub fn done_item() {}\n")
            git_run(repo, "commit", "-qam", "[W1.1] complete item")

            os.makedirs(os.path.join(repo, ".dovahzul"), exist_ok=True)
            ledger = os.path.join(repo, ".dovahzul", "TASK_LEDGER.md")
            with open(ledger, "w", encoding="utf-8") as f:
                f.write(
                    "PHASE: EXECUTING\nCURRENT: W1.1\nNEXT: run W1.1\nUPDATED: 2026-12-07\n"
                    "- [ ] W1.1 complete item\n"
                )
            code, out, _ = run_cli(LEDGER_CHECK, [ledger, "--fix"], cwd=repo)
            self.assertEqual(code, 0, out)
            self.assertIn("RESUME PHASE=VERIFYING CURRENT=NONE", out)


class TestBaselineGuard(unittest.TestCase):
    def test_07_all_five_checks_pass_and_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_git_repo(tmp)
            sha = git_run(repo, "rev-parse", "HEAD")
            os.makedirs(os.path.join(repo, ".dovahzul"), exist_ok=True)
            guard = os.path.join(repo, ".dovahzul", "baseline_guard.json")
            spec = {
                "baseline": {"branch": "main", "sha": sha},
                "checks": [
                    {"id": "G1", "type": "ancestor", "commit": sha},
                    {"id": "G2", "type": "file_exists", "path": "app.rs"},
                    {"id": "G3", "type": "file_absent", "path": "legacy.rs"},
                    {"id": "G4", "type": "contains", "path": "app.rs", "pattern": r"fn\s+keep_me", "regex": True},
                    {"id": "G5", "type": "not_contains", "path": "app.rs", "pattern": "bad_api", "regex": False},
                ],
            }
            with open(guard, "w", encoding="utf-8") as f:
                json.dump(spec, f)
            code, out, _ = run_cli(BASELINE_GUARD, [guard], cwd=repo)
            self.assertEqual(code, 0, out)
            self.assertIn("RESULT OK 5/5", out)

            with open(os.path.join(repo, "app.rs"), "w", encoding="utf-8") as f:
                f.write("bad_api()\n")
            with open(os.path.join(repo, "legacy.rs"), "w", encoding="utf-8") as f:
                f.write("back\n")
            code2, out2, _ = run_cli(BASELINE_GUARD, [guard], cwd=repo)
            self.assertEqual(code2, 1, out2)
            self.assertIn("RESULT REGRESSION 2/5", out2)

    def test_08_corrupt_json_and_invalid_regex_exit_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad_json = os.path.join(tmp, "bad.json")
            with open(bad_json, "w", encoding="utf-8") as f:
                f.write("{not valid json")
            code, out, err = run_cli(BASELINE_GUARD, [bad_json, "--json"])
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", err)
            data = json.loads(out)
            self.assertIn("invalid guard JSON", data["error"])

            with open(os.path.join(tmp, "t.txt"), "w", encoding="utf-8") as f:
                f.write("hello\n")
            bad_rx = os.path.join(tmp, "rx.json")
            with open(bad_rx, "w", encoding="utf-8") as f:
                json.dump({"checks": [{"id": "G1", "type": "contains", "path": "t.txt", "pattern": "[unclosed", "regex": True}]}, f)
            code2, out2, err2 = run_cli(BASELINE_GUARD, [bad_rx], cwd=tmp)
            self.assertEqual(code2, 1)
            self.assertNotIn("Traceback", err2)
            self.assertIn("invalid regex", out2)


class TestLintPrompt(unittest.TestCase):
    def test_09_leftover_cmd_placeholder_caught_while_report_exempt(self):
        prompt = "# 标题\n1. 验收：`<命令>`\n2. 真实：`cargo test`\n"
        code, out, _ = run_cli(LINT_PROMPT, ["-", "--level", "L1"], stdin_text=prompt)
        self.assertEqual(code, 1, out)
        self.assertIn("E02", out)

        exempt = "# 标题\n1. 真实：`cargo test`\n- 【REPORT-01】\n  3. 已执行的验证命令：每行 `<命令> → <退出码>`。\n"
        code2, out2, _ = run_cli(LINT_PROMPT, ["-", "--level", "L1"], stdin_text=exempt)
        self.assertNotEqual(code2, 1, out2)
        self.assertNotIn("E02", out2)

    def test_10_non_whitelisted_and_path_commands_accepted(self):
        for cmd in ("bundle exec rspec", "swift test", "flutter test", "./scripts/test.sh"):
            prompt = f"# 修复\n## 验收\n1. 运行 `{cmd}`，退出码为 0。\n"
            code, out, _ = run_cli(LINT_PROMPT, ["-", "--level", "L1"], stdin_text=prompt)
            self.assertNotIn("E04", out, f"{cmd} falsely flagged E04:\n{out}")

    def test_11_english_vague_and_placeholder_detected(self):
        prompt = "# Fix auth\n1. Update <command> and add some tests appropriately.\n2. Run `pytest`.\n"
        code, out, _ = run_cli(LINT_PROMPT, ["-", "--level", "L1"], stdin_text=prompt)
        self.assertEqual(code, 1, out)
        self.assertIn("E02", out)
        self.assertIn("W01", out)

    def test_12_cmp01_hardcoded_commit_vs_git01c_conflict(self):
        prompt = (
            "# 任务\n\n## 零、压缩恢复协议【CMP-01】\n"
            "1. 账本 `.dovahzul/TASK_LEDGER.md`。\n"
            "5.2 提交代码，提交信息以 `[<项ID>] ` 开头。\n"
            "## 一、模式\n- 【MODE-AUTO】x\n- 【GIT-01-C】禁止任何 git 写操作。\n"
            "- 【TEST-01】x\n- 【STOP-01】x\n- 【PRI-01】x\n- 【CMP-03】x\n- 【REPORT-01】x\n"
            "- 明确不做：无\n1. 运行 `cargo test`。\n"
        )
        code, out, _ = run_cli(LINT_PROMPT, ["-", "--level", "L2"], stdin_text=prompt)
        self.assertEqual(code, 1, out)
        self.assertIn("E06", out)

        ro_prompt = "# 只读\n- 【RO-01】本任务为只读。\n1. 运行 `cargo test`。\n"
        code2, out2, _ = run_cli(LINT_PROMPT, ["-", "--level", "L1"], stdin_text=ro_prompt)
        self.assertNotIn("E06", out2)


class TestInitRenderAndProbe(unittest.TestCase):
    def test_13_init_ledger_rejects_missing_id_and_supports_auto_id(self):
        code, _, err = run_cli(INIT_LEDGER, ["--title", "t", "--goal", "g", "--item", "missing id"])
        self.assertEqual(code, 1)
        self.assertIn("missing W<wave>.<num> ID prefix", err)

        code2, out2, _ = run_cli(
            INIT_LEDGER,
            ["--title", "t", "--goal", "g", "--item", "auto item", "--auto-id", "--commit-prefix", "[agentA:<项ID>]"],
        )
        self.assertEqual(code2, 0, out2)
        self.assertIn("CURRENT: W1.1", out2)
        self.assertIn("COMMIT_PREFIX: [agentA:<项ID>]", out2)

    def test_14_render_prompt_expands_skeleton_a(self):
        code, out, err = run_cli(RENDER_PROMPT, ["--skeleton", "A"])
        self.assertEqual(code, 0, err)
        self.assertNotIn("{{", out)
        self.assertIn("【CMP-01】", out)
        self.assertIn("【TEST-01】", out)

    def test_15_probe_repo_detects_subproject_monorepo(self):
        with tempfile.TemporaryDirectory() as tmp:
            backend = os.path.join(tmp, "backend")
            os.makedirs(backend)
            with open(os.path.join(backend, "Cargo.toml"), "w", encoding="utf-8") as f:
                f.write('[package]\nname = "api"\nversion = "0.1.0"\n')
            code, out, _ = run_cli(PROBE_REPO, [tmp, "--json"])
            self.assertEqual(code, 0, out)
            data = json.loads(out)
            self.assertTrue(any("backend/ (rust)" in m for m in data["monorepo"]), data)

    def test_16_init_ledger_install_hooks_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_git_repo(tmp)
            code, out, _ = run_cli(
                INIT_LEDGER,
                ["--title", "t", "--goal", "g", "--item", "W1.1 x", "--out", ".dovahzul/TASK_LEDGER.md",
                 "--repo", repo, "--install-tools", "--install-hooks"],
            )
            self.assertEqual(code, 0, out)
            hook_path = os.path.join(repo, ".git", "hooks", "pre-commit")
            self.assertTrue(os.path.isfile(hook_path))
            with open(hook_path, encoding="utf-8") as f:
                txt = f.read()
            self.assertIn("# dovahzul-baseline-guard start", txt)

            code2, out2, _ = run_cli(
                INIT_LEDGER,
                ["--title", "t", "--goal", "g", "--item", "W1.1 x", "--repo", repo, "--install-hooks"],
            )
            self.assertEqual(code2, 0, out2)
            self.assertIn("SKIP hook already installed", out2)

    def test_17_base_sha_blocks_old_task_commit_false_positive(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_git_repo(tmp)
            with open(os.path.join(repo, "app.rs"), "a", encoding="utf-8") as f:
                f.write("pub fn old_task() {}\n")
            git_run(repo, "commit", "-qam", "[W1.1] old task from last week")

            ledger = os.path.join(repo, ".dovahzul", "TASK_LEDGER.md")
            code, out, err = run_cli(
                INIT_LEDGER,
                ["--title", "new task", "--goal", "g", "--item", "W1.1 new work", "--item", "W1.2 more",
                 "--out", ledger, "--repo", repo],
            )
            self.assertEqual(code, 0, out + err)
            code2, out2, _ = run_cli(LEDGER_CHECK, [ledger, "--fix"], cwd=repo)
            self.assertEqual(code2, 0, out2)
            self.assertIn("CURRENT=W1.1", out2)
            self.assertIn("DONE=0/2", out2)

    def test_18_done_with_blocked_item_fails_and_fatal_does_not_rewrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_git_repo(tmp)
            os.makedirs(os.path.join(repo, ".dovahzul"), exist_ok=True)
            ledger = os.path.join(repo, ".dovahzul", "TASK_LEDGER.md")
            orig = "PHASE: DONE\nCURRENT: NONE\nNEXT: none\nUPDATED: 2026-12-07\n- [!] W1.1 blocked\n"
            with open(ledger, "w", encoding="utf-8") as f:
                f.write(orig)
            code, out, _ = run_cli(LEDGER_CHECK, [ledger, "--fix"], cwd=repo)
            self.assertEqual(code, 1, out)
            self.assertIn("blocked item(s) remain", out)
            with open(ledger, encoding="utf-8") as f:
                self.assertEqual(f.read(), orig)

    def test_19_baseline_guard_index_source_and_empty_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_git_repo(tmp)
            os.makedirs(os.path.join(repo, ".dovahzul"), exist_ok=True)
            guard = os.path.join(repo, ".dovahzul", "baseline_guard.json")
            with open(guard, "w", encoding="utf-8") as f:
                json.dump({"checks": [{"id": "G1", "type": "contains", "path": "app.rs", "pattern": "keep_me"}]}, f)

            # Remove keep_me in staged index, but restore it in disk worktree
            app = os.path.join(repo, "app.rs")
            with open(app, "w", encoding="utf-8") as f:
                f.write("pub fn deleted() {}\n")
            git_run(repo, "add", "app.rs")
            with open(app, "w", encoding="utf-8") as f:
                f.write("pub fn keep_me() {}\n")

            c_wt, out_wt, _ = run_cli(BASELINE_GUARD, ["--source", "worktree", guard], cwd=repo)
            self.assertEqual(c_wt, 0, out_wt)
            c_idx, out_idx, _ = run_cli(BASELINE_GUARD, ["--source", "index", guard], cwd=repo)
            self.assertEqual(c_idx, 1, out_idx)
            self.assertIn("FAIL G1", out_idx)

            empty_g = os.path.join(repo, ".dovahzul", "empty.json")
            with open(empty_g, "w", encoding="utf-8") as f:
                f.write("{}")
            c_emp, out_emp, _ = run_cli(BASELINE_GUARD, [empty_g], cwd=repo)
            self.assertEqual(c_emp, 1, out_emp)
            self.assertIn("no checks", out_emp)

    def test_20_init_ledger_no_overwrite_and_linked_worktree_hooks(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_git_repo(tmp)
            wt = os.path.join(tmp, "wt1")
            git_run(repo, "worktree", "add", "-b", "wt-branch", wt)

            ledger = os.path.join(wt, ".dovahzul", "TASK_LEDGER.md")
            c1, out1, err1 = run_cli(
                INIT_LEDGER,
                ["--title", "t", "--goal", "g", "--item", "W1.1 x", "--out", ledger, "--repo", wt, "--install-hooks"],
            )
            self.assertEqual(c1, 0, out1 + err1)
            self.assertIn("INSTALLED", out1)

            # Second init without --force must fail and preserve file
            c2, _, err2 = run_cli(
                INIT_LEDGER,
                ["--title", "overwrite", "--goal", "g", "--item", "W1.1 y", "--out", ledger, "--repo", wt],
            )
            self.assertEqual(c2, 1)
            self.assertIn("already exists", err2)
            with open(ledger, encoding="utf-8") as f:
                self.assertIn("W1.1 x", f.read())


if __name__ == "__main__":
    unittest.main()
