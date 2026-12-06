# 智能体适配说明

龙语者以 Codex 为基准编写。目标是其他智能体时，按本表调整。

| 项目 | Codex（CLI / 云端） | Claude Code | Antigravity | Cursor |
|---|---|---|---|---|
| 仓库规则文件 | `AGENTS.md`（支持子目录分层） | `CLAUDE.md`（也可在其中引用 `AGENTS.md`） | `AGENTS.md`、`.agents/rules/` | `.cursor/rules/*.mdc`、`AGENTS.md` |
| 技能目录 | `~/.codex/skills/` | `~/.claude/skills/`、`.claude/skills/` | `~/.agents/skills/`、`.agents/skills/` | 视版本而定 |
| 账本钩子放置 | `AGENTS.md` | `CLAUDE.md` | `AGENTS.md` | `.cursor/rules/ledger.mdc`（alwaysApply） |
| 云端任务注意 | 每个任务全新检出：账本必须纳入版本控制；网络默认关闭，验证命令不能依赖外网 | — | — | — |
| 审批 / 沙箱 | 有 approval 与 sandbox 模式；建议让用户在启动参数中设置，提示词中不写绕过审批的内容 | 有权限模式与 hooks | 有终端审批策略 | 有 Agent 审批设置 |
| 推荐方言强度 | 完整 Codex 方言 | 可放宽 D7、D10，其余保留 | 完整方言 | 完整方言 |

## 推理强度建议

| 骨架 | 建议 |
|---|---|
| A、I、J、K | 高 |
| B、G、H | 中到高 |
| C | 中 |
| D、E、F、L | 低到中（指令型，不需要深推理） |

## GPT-6 Astra / Sol 行为记录（由维护者按实测补充）

| 字段 | Astra | Sol |
|---|---|---|
| 停下来确认的倾向 | TODO(maintainer) | TODO(maintainer) |
| 压缩触发频率 / 压缩后表现 | TODO(maintainer) | TODO(maintainer) |
| 对强调词的敏感度 | TODO(maintainer) | TODO(maintainer) |
| 中文提示词理解表现 | TODO(maintainer) | TODO(maintainer) |
| 已知有效的条款 | TODO(maintainer) | TODO(maintainer) |
