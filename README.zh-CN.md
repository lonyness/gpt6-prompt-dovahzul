<div align="center">

<img src="assets/gpt-dragon-logo.jpg" width="180" alt="GPT-6 Prompt · Dovahzul Logo" />

# GPT-6 Prompt Engineering · Dovahzul（龙语者）

**Speak the Dragon Tongue to Literal Coding Agents.**  
面向 **Codex（含 GPT-6 Astra / Sol）**、**Claude Code**、**Grok Build**、**Antigravity** 的「Codex 方言」提示词架构师 Skill。

[![Release](https://img.shields.io/github/v/release/lonyness/gpt6-prompt-dovahzul?style=flat-square&color=blue)](https://github.com/lonyness/gpt6-prompt-dovahzul/releases)
[![Validate](https://img.shields.io/github/actions/workflow/status/lonyness/gpt6-prompt-dovahzul/validate.yml?style=flat-square&label=validate)](https://github.com/lonyness/gpt6-prompt-dovahzul/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=flat-square)](LICENSE)
[![Python 3 Stdlib](https://img.shields.io/badge/Python-3%20Stdlib%20Only-3776AB?style=flat-square)](scripts/)
[![AgentSkills](https://img.shields.io/badge/Spec-agentskills.io-purple?style=flat-square)](https://agentskills.io)

[English](README.md) | **简体中文**

</div>

---

## 为什么需要 Dovahzul？

在《上古卷轴》中，**Dovahzul** 是巨龙的语言——充满力量，但也极其严苛、字面化。  
新一代强推理编码智能体（尤其是 Codex）就像一条强大却死板的巨龙：**字面执行、阅读人类口语能力差、上下文一压缩就失忆混乱**。

| 常见翻车现场 | Dovahzul 的解法 |
|---|---|
| 口语里带代词、模糊词、隐含前提 → 字面跑偏或冲突停工 | **Codex 方言 12 律**：一行一动、零代词零模糊词、四标准约束词、显式优先级 |
| 长任务触发上下文压缩 → 丢红线、重做已完成项、重新规划 | **磁盘状态机（10 条机制）**：自包含账本 + `CURRENT/NEXT` 单指针 + `[项ID]` 提交证据对账 |
| 写完计划就停工等你点确认 | **执行模式 `AUTO` / `GATED`** + 4 条允许提前停止白名单 |
| 假完工，甚至删断言 / 加 skip 让测试通过 | **机械命令验收** + 防作弊 `TEST-01` + 3 次失败熔断 `STOP-01` |
| 人工改完代码或发版 → 下轮被 Agent 顺手回退 | **基线锁定骨架 D** + 机械防回退守卫 `baseline_guard.py` |

### 实测效果一览

```text
# 1. 发送给 Codex 前的机械自检（拦截规则冲突、模糊词、漏防作弊）
$ python scripts/lint_prompt.py my_prompt.md --level L2
ERROR E06    --  规则冲突：RO-01 只读 与 GIT-01-A 每项提交 同时出现
WARN  W01   L14  模糊词「适当」：改为具体数字/路径/命令【D3】
WARN  W06    --  实现/修复类提示词缺少防作弊【TEST-01】

# 2. 上下文压缩后机械对账恢复（核对账本 [x] 与 git log [项ID] 提交证据）
$ python .dovahzul/ledger_check.py .dovahzul/TASK_LEDGER.md
RESUME PHASE=EXECUTING CURRENT=W2.1
DONE=2/4 BLOCKED=0
LAST_COMMIT=9a4c21e [W1.2] migrate order routes
NEXT=执行 W2.1 迁移 billing 模块接口至 src/routes_v2/billing.rs
```

---

## 一键让 Agent 自己安装（推荐）

直接把下面这段提示词复制发给你的 **Claude Code / Grok Build / Codex / Antigravity**，它会自动识别自身平台、完成安装并跑完自检：

```text
请帮我安装 Dovahzul（龙语者）Skill，按以下步骤执行，不要省略验证：
1. 仓库地址：https://github.com/lonyness/gpt6-prompt-dovahzul.git
2. 根据你当前所处的 Agent 平台选择全局安装目录：
   - Claude Code -> ~/.claude/skills/dovahzul
   - Grok Build  -> ~/.grok/skills/dovahzul
   - Codex       -> ~/.codex/skills/dovahzul
   - Antigravity -> ~/.agents/skills/dovahzul
3. 如果目标目录已存在，则进入该目录执行 `git pull --ff-only`；否则执行 `git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git <目标目录>`。
4. 进入 `<目标目录>` 运行 `python scripts/validate_skill.py`（Windows 如无 `python` 命令则用 `py -3 scripts/validate_skill.py`），确认输出包含 `PASS` 且退出码为 0。
5. 汇报：最终安装路径、当前 git commit 短哈希、以及 `validate_skill.py` 的输出结果。
```

---

## 手动安装指南

本 Skill 遵循 [agentskills.io](https://agentskills.io) 渐进式披露规范，零第三方依赖（仅需 Git 与 Python 3 标准库）。

<details open>
<summary><b>1. Claude Code</b></summary>

- **全局安装**（所有项目生效）：
  ```bash
  # macOS / Linux
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git ~/.claude/skills/dovahzul
  ```
  ```powershell
  # Windows PowerShell
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git "$HOME\.claude\skills\dovahzul"
  ```
- **项目级安装**（仅当前仓库生效）：
  ```bash
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git .claude/skills/dovahzul
  ```

</details>

<details open>
<summary><b>2. Grok Build</b></summary>

- **全局安装**（推荐放到 `~/.grok/skills/`；Grok Build 也原生兼容 `~/.agents/skills/` 与 `~/.claude/skills/`）：
  ```bash
  # macOS / Linux
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git ~/.grok/skills/dovahzul
  ```
  ```powershell
  # Windows PowerShell
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git "$HOME\.grok\skills\dovahzul"
  ```
- **项目级安装**：
  ```bash
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git .grok/skills/dovahzul
  ```
- **自定义路径**（可选，在 `~/.grok/config.toml` 中配置）：
  ```toml
  [skills]
  paths = ["~/my-skills"]
  ```

</details>

<details open>
<summary><b>3. Codex（CLI / 云端）</b></summary>

- **全局安装**：
  ```bash
  # macOS / Linux
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git ~/.codex/skills/dovahzul
  ```
  ```powershell
  # Windows PowerShell
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git "$HOME\.codex\skills\dovahzul"
  ```
- **项目级安装**：
  ```bash
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git .codex/skills/dovahzul
  ```

</details>

<details open>
<summary><b>4. Antigravity</b></summary>

- **全局安装**：
  ```bash
  # macOS / Linux
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git ~/.agents/skills/dovahzul
  ```
  ```powershell
  # Windows PowerShell
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git "$HOME\.agents\skills\dovahzul"
  ```
- **项目级安装**：
  ```bash
  git clone https://github.com/lonyness/gpt6-prompt-dovahzul.git .agents/skills/dovahzul
  ```

</details>

### 验证安装 & 更新

```bash
cd <安装目录>
python scripts/validate_skill.py   # 预期：PASS ...
git pull --ff-only                 # 后续一键更新
```

---

## 核心能力一览

### 龙语七律
1. **Codex 方言**：一行一个动作、零代词、零模糊词、约束词仅限 `必须 / 禁止 / 允许 / 如果…则…`。
2. **磁盘状态机与压缩恢复协议**：自包含固定区账本 + `CURRENT/NEXT` 单指针 + `[项ID]` 提交证据 + `AGENTS.md` 钩子 + 4 行恢复自检。
3. **零冲突与显式优先级**：默认 `安全红线 > 范围边界 > 验收通过 > 交付速度`，消除字面死抠停工。
4. **执行模式与停止白名单**：显式声明 `AUTO` 或 `GATED`，只在 4 类情况允许提前暂停。
5. **权限分离与基线锁定**：高风险操作与常规编码解耦；外部改动用 `BASE-01` 与机械守卫锁定。
6. **机械验收、防作弊与熔断**：真实命令验收 + `TEST-01` 防改测试作弊 + `STOP-01` 3 次失败熔断。
7. **最小充分（L0–L3 分级）**：小改动不套重型状态机，大任务必带全套恢复协议。

### 13 套场景骨架（`references/skeletons.md`）

| 骨架 | 适用场景 | 骨架 | 适用场景 |
|---|---|---|---|
| **A** | 长周期多阶段实现 / 迁移（L2–L3） | **H** | 性能优化（基线对比 + 不达标回滚） |
| **B** | 只读审计 / PR 评审（`RO-01` 白名单） | **I** | 新功能分阶段门控（`GATED`） |
| **C** | 闭环修 Bug + 真实环境验收 | **J** | 契约先行重构 / 跨语言对齐 |
| **D** | 外部变更基线锁定同步 | **K** | 多智能体并行分工（文件归属表） |
| **E** | **压缩后 / 新会话续跑短句** | **L** | 生成 / 瘦身 `AGENTS.md` |
| **F** | 纠偏止损（撤销越界改动） | **M** | 旧提示词瘦身迁移至 Codex 方言 |
| **G** | 疑难诊断（只诊断不改代码） | | |

---

## 配套脚本（零依赖 Python 3 标准库）

| 脚本 | 执行侧 | 作用 |
|---|---|---|
| [`scripts/probe_repo.py`](scripts/probe_repo.py) | 编写侧 | 探测仓库真实的 fmt / lint / test / build 命令、CI 命令、规则文件与 git 状态，杜绝编造命令 |
| [`scripts/lint_prompt.py`](scripts/lint_prompt.py) | 编写侧 | 机械自检：残留占位符、规则冲突、模糊词/代词、缺少验证命令、凭据泄露、缺少防作弊/熔断 |
| [`scripts/init_ledger.py`](scripts/init_ledger.py) | 编写侧 | 生成规范 `TASK_LEDGER.md`、`AGENTS.md` 钩子片段，并可 `--install-tools` 安装执行侧脚本 |
| [`scripts/baseline_snapshot.py`](scripts/baseline_snapshot.py) | 编写侧 | 从 git 历史自动生成骨架 D 基线通知与 `baseline_guard.json` |
| [`scripts/validate_skill.py`](scripts/validate_skill.py) | 仓库 CI | 校验 `SKILL.md` frontmatter/行数、脚本编译、全部 `examples/` 通过 lint |
| [`assets/executor/ledger_check.py`](assets/executor/ledger_check.py) | 执行侧 | 恢复时核对账本 `[x]` 与 `git log` `[项ID]` 证据，支持 `--fix` 自动修正并输出 4 行恢复自检 |
| [`assets/executor/baseline_guard.py`](assets/executor/baseline_guard.py) | 执行侧 | 机械校验外部基线提交/文件/关键符号未被回退，可接入波次门禁 |

---

## 快速触发示例

安装后在对话中直接说：

- **拆分长任务（抗压缩）**：「用龙语者帮我写一段给 Codex 的提示词：把 user、order、billing 三个模块迁移到 axum，分波次推进，防止压缩后乱套。」
- **压缩后续跑**：「Codex 刚才压缩后开始重做前面，用龙语者给我一段续跑短句和纠偏指令。」
- **只读深度审查**：「用龙语者生成一个只读审查提示词，排查全仓 todo、unwrap 和 Schema 差异，严禁改代码。」
- **锁外部基线**：「我刚手动提交了热修复，用龙语者生成基线同步通知和 `baseline_guard.json`。」

完整「口语 → 龙语」对照见 [`examples/`](examples/)。

---

## 目录结构

```text
dovahzul/
├── SKILL.md                      # 龙语七律 + 7 步工作流 + 骨架索引 + 输出契约
├── README.md / README.zh-CN.md   # 英文（默认）与简体中文文档
├── CONTRIBUTING.md               # 贡献指南
├── CHANGELOG.md                  # 变更日志
├── LICENSE                       # MIT License
├── references/
│   ├── codex-dialect.md          # Codex 方言 12 条细则、强度分级、人工检查表
│   ├── compaction-protocol.md    # 压缩恢复 10 条机制与账本 v1 规范
│   ├── clauses.md                # 18 条带编号原子条款库
│   ├── skeletons.md              # 13 套场景骨架（A–M）
│   ├── failure-modes.md          # 17 种 Codex 失败症状 → 根因 → 对应条款
│   └── agent-profiles.md         # Codex / Claude Code / Grok Build / Antigravity 适配
├── assets/
│   ├── gpt-dragon-logo.jpg       # 西方白龙娘项目 Logo
│   ├── social-preview.png        # 1280x640 GitHub 社交分享封面图
│   ├── TASK_LEDGER.template.md   # 账本模板（v1）
│   ├── AGENTS.template.md        # AGENTS.md 模板（含账本钩子）
│   ├── REPORT.template.md        # 最终汇报模板
│   └── executor/                 # 复制到目标仓库 `.dovahzul/` 的执行侧脚本
│       ├── ledger_check.py
│       └── baseline_guard.py
├── scripts/                      # 编写侧与 CI 校验脚本
├── examples/                     # 口语 → 龙语完整对照
└── .github/workflows/validate.yml
```

---

## License

[MIT](LICENSE)
