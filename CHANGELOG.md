# Changelog

## 2.0.0 - 2026-12-06

### Added
- **Codex 方言规范** (`references/codex-dialect.md`)：12 条句式规则、强度分级、改写示例与人工检查表。
- **抗上下文压缩恢复协议** (`references/compaction-protocol.md`)：10 条机制、自包含固定区账本 v1、`CURRENT/NEXT` 单指针、`[项ID]` 提交证据对账、4 行恢复自检。
- **原子条款库** (`references/clauses.md`)：`CMP-01~03`、`MODE-AUTO/GATED`、`ASK-01`、`PRI-01`、`RO-01`、`SCOPE-01`、`SEC-01`、`ENV-01`、`GIT-01`、`TEST-01`、`STOP-01`、`REG-01`、`REPRO-01`、`DIAG-01`、`PERF-01`、`CONTRACT-01`、`BASE-01`、`REPORT-01`。
- **13 套骨架（A–M）** (`references/skeletons.md`)：新增续跑（E）、纠偏止损（F）、只诊断（G）、性能优化（H）、新功能分阶段门控（I）、契约先行重构（J）、多智能体并行分工（K）、AGENTS.md 瘦身（L）、旧提示词瘦身迁移（M）。
- **失败模式对照表与智能体适配** (`references/failure-modes.md`, `references/agent-profiles.md`)。
- **配套模板** (`assets/TASK_LEDGER.template.md`, `assets/AGENTS.template.md`, `assets/REPORT.template.md`)。
- **7 个零依赖 Python 脚本**：`probe_repo.py`、`lint_prompt.py`、`init_ledger.py`、`baseline_snapshot.py`、`validate_skill.py`，以及执行侧 `assets/executor/ledger_check.py`、`assets/executor/baseline_guard.py`。
- **3 组「口语 → 龙语」完整示例** (`examples/`) 与 GitHub Actions 自检工作流 (`.github/workflows/validate.yml`)。

### Changed
- 重写 `SKILL.md`：修复 5 处内部规则冲突（两层回归、提交前缀证据、只读路径白名单、防作弊与熔断），补齐 L0–L3 分级、工作流与输出契约；将「敏感边界解耦」更名为「权限分离与基线锁定」。
- 修正 `README.md` 中 Claude Code 安装路径并移除无依据夸大表述。

## 1.0.0 - 2026-12-06

- Initial release: 龙语六律 + 四大通用骨架（A–D）。
