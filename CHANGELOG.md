# Changelog

## 0.2.1 - 2026-12-07

### Fixed
- **任务级提交隔离 (`BASE_SHA`)** (`assets/TASK_LEDGER.template.md`, `scripts/init_ledger.py`, `assets/executor/ledger_check.py`)：账本头部新增 `BASE_SHA` 字段，初始化时自动记录当前 `HEAD`；`ledger_check.py` 仅扫描 `BASE_SHA..HEAD` 之后的提交，杜绝历史旧任务的 `[W1.1]` 误将新任务自动打勾。
- **阻塞项完成态拦截与原子回写** (`assets/executor/ledger_check.py`)：存在 `[!]` 阻塞项时禁止标为 `PHASE: DONE`；出现致命结构错误时禁止回写账本；正常 `--fix` 改为临时文件 + `os.replace()` 原子替换。
- **`pre-commit` 检查暂存区与空配置拦截** (`assets/executor/baseline_guard.py`, `scripts/init_ledger.py`)：新增 `--source worktree|index`（`pre-commit` 默认用 `--source index` 校验即将提交的 Git 暂存区内容）；空 `checks` 配置返回退出码 `1`。
- **Git Linked Worktree 钩子安装与防覆盖保护** (`scripts/init_ledger.py`)：改用 `git rev-parse --git-path hooks` 兼容多 worktree 与 `core.hooksPath`，失败时返回非零退出码；目标账本已存在时默认拒绝覆盖（需显式 `--force`）。
- **新增 4 个端到端回归测试** (`tests/test_scripts.py` `test_17`–`test_20`，总计 20 项测试)。

## 0.2.0 - 2026-12-07

### Added
- **确定性骨架展开器** (`scripts/render_prompt.py`)：支持 `--list`、`--skeleton`、`--var`、`--out`，自动展开 `references/skeletons.md` 中的 `{{条款ID}}`。
- **标准库端到端测试集** (`tests/test_scripts.py`)：覆盖 `ledger_check.py`、`baseline_guard.py`、`lint_prompt.py`、`init_ledger.py`、`render_prompt.py` 与 `probe_repo.py`。
- **可选 Git `pre-commit` 基线守卫钩子** (`scripts/init_ledger.py --install-hooks`)：非破坏性幂等追加 `.dovahzul/baseline_guard.py` 检查。
- **4 组高频示例** (`examples/04~07`)：覆盖基线锁定（骨架 D）、压缩续跑与纠偏（骨架 E+F）、只诊断不修改（骨架 G）、多智能体并行分工（骨架 K）。
- **GPT-6 系列实测行为档案** (`references/agent-profiles.md`) 与高频压缩规律 `F18` (`references/failure-modes.md`)，脱敏统计自 18 次真实工程会话。
- **Ubuntu + Windows 双平台 CI 矩阵** (`.github/workflows/validate.yml`)。

### Changed
- **修复账本同提交原子顺序与 `CMP-01` / `GIT-01-B/C` 冲突** (`references/clauses.md`, `assets/TASK_LEDGER.template.md`, `references/compaction-protocol.md`)：改为 verify 通过 → 更新账本 → 与业务改动同提交落盘，并显式兼容无提交模式。
- **加固执行侧脚本** (`assets/executor/ledger_check.py`, `assets/executor/baseline_guard.py`)：区分 `fatal_errors` 与 `fixable_errors` 退出码、支持 `git revert` 栈抵消、激活头部 `COMMIT_PREFIX` 隔离多智能体、优雅处理损坏 JSON 与非法正则。
- **修复 L1 无账本条款越界** (`references/clauses.md`, `references/skeletons.md`)：`STOP-01` / `MODE-AUTO` / `SCOPE-01` / `REPORT-01` 全部兼容无账本模式。
- **升级静态门禁与探测脚本** (`scripts/lint_prompt.py`, `scripts/probe_repo.py`, `scripts/baseline_snapshot.py`, `scripts/validate_skill.py`)：收紧 `<命令>` 占位符白名单、扩充跨语言命令识别、启用 `in_fence` 隔离、支持英文方言检查、补齐 5 类基线守卫参数与 8 项仓库自检。
- **修正脚本调用路径约定** (`SKILL.md`)：明确 `<SKILL_DIR>` 绝对路径调用方式。

## 0.1.0 - 2026-12-06

首个早期发行版（Early Release）。

### Added
- **龙语七律 & 7 步工作流** (`SKILL.md`)：面向 Codex（含 GPT-6 Astra / Sol）、Claude Code、Grok Build、Antigravity 的结构化提示词架构。
- **Codex 方言规范** (`references/codex-dialect.md`)：12 条句式规则、强度分级与人工检查表。
- **抗上下文压缩恢复协议** (`references/compaction-protocol.md`)：10 条机制、自包含固定区账本 v1、`CURRENT/NEXT` 单指针、`[项ID]` 提交证据对账、4 行恢复自检。
- **原子条款库** (`references/clauses.md`)：18 条带编号条款。
- **13 套场景骨架（A–M）** (`references/skeletons.md`)。
- **失败模式对照表与智能体适配** (`references/failure-modes.md`, `references/agent-profiles.md`)。
- **7 个零依赖 Python 3 标准库脚本**与 **3 组示例**。
