# 🐉 Dovahzul（龙语者）v2

> **Speak the Dragon Tongue to Literal Coding Agents.**  
> 面向 Codex（含 GPT-6 Astra / Sol）、Claude Code、Antigravity、Cursor 的「Codex 方言」提示词架构师 Skill。

---

## 为什么做 Dovahzul？

Codex 等字面执行型编码智能体推理很强，但**死板、阅读人类口语能力差、上下文压缩后极易失忆混乱**：

- 口语里带代词、模糊词、隐含前提 → 按字面跑偏，或两条规则隐含冲突直接停工；
- 长任务触发上下文压缩 → 丢失红线、重做已完成项、从头重新规划、推翻已定方案；
- 没有明确授权 → 停在计划阶段等你点头；
- 没有机械验收与防作弊 → 口头汇报「应该可以」，甚至删断言、加 skip 让测试通过；
- 外部人工改完代码或发版 → 下一轮顺手覆盖回退。

**Dovahzul v2** 把实战经验沉淀为一套完整的工程化 Skill：

- **龙语七律 + Codex 方言**：一行一个动作、零代词零模糊词、四个标准约束词（必须 / 禁止 / 允许 / 如果…则…）、显式优先级。
- **抗压缩磁盘状态机（10 条机制）**：自包含固定区账本 + `CURRENT/NEXT` 单指针 + `[项ID]` 提交证据对账 + `AGENTS.md` 钩子 + 4 行恢复自检。
- **原子条款库 + 13 套场景骨架（A–M）**：覆盖长周期迁移、只读审计、闭环修 Bug、基线锁定、压缩续跑、纠偏止损、只诊断、性能优化、分阶段门控、契约先行重构、多智能体分工、AGENTS.md 瘦身、旧提示词迁移。
- **7 个零依赖 Python 脚本**：编写侧负责探测真实仓库命令、机械 lint 自检、初始化账本、生成基线快照与技能校验；执行侧负责账本与 git 历史对账、基线防回退守卫。

---

## 快速安装

本 Skill 遵循 [agentskills.io](https://agentskills.io) 规范（渐进式披露：`SKILL.md` + `references/` + `assets/` + `scripts/`），仅依赖 Python 3 标准库。

### Antigravity / 通用 `~/.agents/skills`
```bash
git clone https://github.com/lonyness/dovahzul.git ~/.agents/skills/dovahzul
```

### Codex CLI
```bash
git clone https://github.com/lonyness/dovahzul.git ~/.codex/skills/dovahzul
```

### Claude Code
```bash
git clone https://github.com/lonyness/dovahzul.git ~/.claude/skills/dovahzul
```
项目级安装可复制到仓库的 `.claude/skills/dovahzul/` 或 `.agents/skills/dovahzul/`。

---

## 使用示例

安装后在对话中直接触发：

- **拆分长任务（抗压缩）**：
  > 「用龙语者帮我写一段给 Codex 的提示词：把 user、order、billing 三个模块迁移到 axum，分波次推进，防止压缩后乱套。」
- **压缩后续跑**：
  > 「Codex 刚才压缩了开始重做前面，用龙语者给我一段续跑短句和纠偏指令。」
- **只读深度审查**：
  > 「用龙语者生成一个只读审查提示词，排查全仓 todo、unwrap 和 Schema 差异，严禁改代码。」
- **外部改完后锁基线**：
  > 「我刚手动提交了热修复，用龙语者生成基线同步通知和 baseline_guard.json，防止下轮被回退。」

完整「口语 → 龙语」对照见 [`examples/`](examples/)。

---

## 配套脚本（零外部依赖，Python 3 标准库）

| 脚本 | 角色 | 用途 |
|---|---|---|
| `scripts/probe_repo.py` | 编写侧 | 探测仓库真实的 fmt / lint / test / build 命令、CI 命令、AGENTS.md 与 git 状态，避免编造命令 |
| `scripts/lint_prompt.py` | 编写侧 | 机械检查提示词：残留占位符、规则冲突、模糊词/代词、缺少验证命令、凭据泄露、缺少防作弊/熔断 |
| `scripts/init_ledger.py` | 编写侧 | 生成符合规范的 `TASK_LEDGER.md`、`AGENTS.md` 钩子片段，并可选复制执行侧脚本到 `.dovahzul/` |
| `scripts/baseline_snapshot.py` | 编写侧 | 从 git 历史生成骨架 D 基线通知与 `baseline_guard.json` |
| `scripts/validate_skill.py` | 仓库自检 | 校验 `SKILL.md` frontmatter/行数、脚本语法、全部 `examples/` 通过 lint |
| `assets/executor/ledger_check.py` | 执行侧 | 恢复时核对账本 `[x]` 与 `git log` `[项ID]` 提交证据，支持 `--fix` 自动修正并输出 4 行恢复自检 |
| `assets/executor/baseline_guard.py` | 执行侧 | 机械校验外部基线提交/文件/关键符号未被回退，可接入每个波次门禁 |

---

## 目录结构

```text
dovahzul/
├── SKILL.md                      # 龙语七律 + 工作流 + 骨架索引 + 输出契约
├── README.md
├── CHANGELOG.md
├── LICENSE
├── references/
│   ├── codex-dialect.md          # Codex 方言 12 条细则、强度分级、人工检查表
│   ├── compaction-protocol.md    # 压缩恢复 10 条机制与账本 v1 规范
│   ├── clauses.md                # 带编号原子条款库（CMP / MODE / RO / TEST / STOP 等）
│   ├── skeletons.md              # 13 套场景骨架（A–M）
│   ├── failure-modes.md          # 17 种 Codex 失败症状 → 根因 → 对应条款
│   └── agent-profiles.md         # Codex / Claude Code / Antigravity / Cursor 适配
├── assets/
│   ├── TASK_LEDGER.template.md   # 账本模板（v1）
│   ├── AGENTS.template.md        # AGENTS.md 模板（含账本钩子）
│   ├── REPORT.template.md        # 最终汇报模板
│   └── executor/
│       ├── ledger_check.py       # 执行侧账本对账脚本
│       └── baseline_guard.py     # 执行侧基线守卫脚本
├── scripts/
│   ├── probe_repo.py             # 仓库真实命令探测
│   ├── lint_prompt.py            # 提示词机械自检
│   ├── init_ledger.py            # 账本生成与工具安装
│   ├── baseline_snapshot.py      # 基线同步与守卫生成
│   └── validate_skill.py         # Skill 仓库自检
├── examples/                     # 口语 → 龙语完整对照
└── .github/workflows/validate.yml
```

---

## License

[MIT](LICENSE)
