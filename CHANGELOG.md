# Changelog

## 0.1.0 - 2026-12-06

首个早期发行版（Early Release）。

### Added
- **龙语七律与 7 步工作流** (`SKILL.md`)：面向 Codex（含 GPT-6 Astra / Sol）、Claude Code、Grok Build、Antigravity 的结构化提示词架构。
- **Codex 方言规范** (`references/codex-dialect.md`)：12 条句式规则（一行一动、零代词、零模糊词、四约束词）、强度分级与人工检查表。
- **抗上下文压缩恢复协议** (`references/compaction-protocol.md`)：10 条机制、自包含固定区账本 v1、`CURRENT/NEXT` 单指针、`[项ID]` 提交证据对账、4 行恢复自检。
- **原子条款库** (`references/clauses.md`)：18 条带编号条款（`CMP`/`MODE`/`ASK`/`PRI`/`RO`/`SCOPE`/`SEC`/`ENV`/`GIT`/`TEST`/`STOP`/`REG`/`REPRO`/`DIAG`/`PERF`/`CONTRACT`/`BASE`/`REPORT`）。
- **13 套场景骨架（A–M）** (`references/skeletons.md`)：覆盖长周期迁移、只读审计、闭环修 Bug、基线锁定、压缩续跑、纠偏止损、只诊断、性能优化、分阶段门控、契约先行重构、多智能体并行分工、AGENTS.md 瘦身、旧提示词迁移。
- **失败模式对照表与智能体适配** (`references/failure-modes.md`, `references/agent-profiles.md`)。
- **配套模板** (`assets/TASK_LEDGER.template.md`, `assets/AGENTS.template.md`, `assets/REPORT.template.md`)。
- **7 个零依赖 Python 3 标准库脚本**：编写侧 `probe_repo.py`、`lint_prompt.py`、`init_ledger.py`、`baseline_snapshot.py`、`validate_skill.py`；执行侧 `assets/executor/ledger_check.py`、`assets/executor/baseline_guard.py`。
- **3 组「口语 → 龙语」完整示例** (`examples/`)、中英文 README 与 GitHub Actions 自检工作流 (`.github/workflows/validate.yml`)。
