# 智能体适配说明

龙语者以 Codex 为基准编写。目标是其他智能体时，按本表调整。

| 项目 | Codex（CLI / 云端） | Claude Code | Grok Build | Antigravity |
|---|---|---|---|---|
| 仓库规则文件 | `AGENTS.md`（支持子目录分层） | `CLAUDE.md`（也可引用 `AGENTS.md`） | `GROK.md`、`AGENTS.md` | `AGENTS.md`、`.agents/rules/` |
| 全局技能目录 | `~/.codex/skills/` | `~/.claude/skills/` | `~/.grok/skills/`（兼容 `~/.agents/skills/`、`~/.claude/skills/`） | `~/.agents/skills/` |
| 项目技能目录 | `.codex/skills/` 或 `.agents/skills/` | `.claude/skills/` | `.grok/skills/`（兼容 `.claude/skills/`） | `.agents/skills/` |
| 账本钩子放置 | `AGENTS.md` | `CLAUDE.md` | `GROK.md` 或 `AGENTS.md` | `AGENTS.md` |
| 云端任务注意 | 每个任务全新检出：账本必须纳入版本控制；网络默认关闭，验证命令不能依赖外网 | — | — | — |
| 审批 / 沙箱 | 有 approval 与 sandbox 模式；建议在启动参数中设置，提示词中不写绕过审批的内容 | 有权限模式与 hooks | 可在 `~/.grok/config.toml` 配置路径与权限 | 有终端审批策略 |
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
