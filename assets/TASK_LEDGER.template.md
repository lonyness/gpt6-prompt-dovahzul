# TASK_LEDGER · {{TITLE}}
<!-- dovahzul-ledger v1 -->
PHASE: EXECUTING
CURRENT: {{CURRENT}}
NEXT: {{NEXT}}
UPDATED: {{UPDATED}}
COMMIT_PREFIX: [<项ID>]
BASE_SHA: {{BASE_SHA}}

## 0. 恢复协议（每次新会话、每次上下文压缩后、每次收到「继续」后，先执行本节）
1. 读取本文件全部内容。第 1–4 节是固定规则，必须遵守。
2. 运行 `git status --short`。
3. 运行 `git log --oneline -30`。
4. 如果 `.dovahzul/ledger_check.py` 存在，则运行 `python .dovahzul/ledger_check.py {{LEDGER_PATH}}`，按输出修正；否则人工执行第 5 步。
5. 对每个 `[x]` 项：如果第 3 步的输出中没有以 `[<项ID>]` 开头的提交，则把该项改回 `[ ]`。
6. 如果存在 `[~]` 项，且工作区有未提交改动，则从该项继续；如果没有未提交改动，则从该项的第一个动作重新开始。
7. 输出以下 4 行，然后从 `CURRENT:` 指向的项继续执行。禁止重新规划。禁止修改第 1–4 节。
   RESUME PHASE=<PHASE> CURRENT=<项ID>
   DONE=<已完成数>/<总数> BLOCKED=<阻塞数>
   LAST_COMMIT=<短哈希> <提交标题>
   NEXT=<NEXT 行原文>

### 0.1 每项执行顺序（禁止调换）
1. 开始前：读取本文件 `CURRENT:` 和 `NEXT:` 行，把该项改为 `[~]`。
2. 执行该项。
3. 运行该项 verify 命令，退出码必须为 0。
4. 更新本文件：把该项改为 `[x]`，`CURRENT:` 改为下一个 `[ ]` 项，`NEXT:` 写下一项的第一个具体动作，更新 `UPDATED:`。
5. 如果启用【GIT-01-A】：将业务改动与本文件一并 `git add` 并提交，提交信息以 `[<项ID>] ` 开头（若提交失败，必须把该项改回 `[~]` 后再排障）。如果启用【GIT-01-B】或【GIT-01-C】：跳过提交，按对应条款在账本该项行尾写入 `| staged:` 或 `| diff:`。

## 1. 目标（固定，禁止修改）
{{GOAL}}

## 2. 红线与明确不做（固定，禁止修改）
{{RED_LINES}}

## 3. 优先级（固定，禁止修改）
1. 规则冲突时：安全红线 > 范围边界 > 验收通过 > 交付速度。

## 4. 验证命令（固定，禁止修改）
{{VERIFY}}

## 5. 任务清单
{{ITEMS}}

## 6. 决策日志（只追加，禁止修改已有行）
- D0 {{UPDATED}}：账本初始化。

## 7. 阻塞项
- 无
