# 示例 2：只读深度审计（L1 · 骨架 B）

## 原始口语需求

> 帮我叫 Codex 查一下全仓有没有没写完的 todo、unwrap 还有数据库表结构和代码模型对不上的地方，千万别改代码。另外 `src/legacy/` 已经决定废弃不管了，别报出来刷屏。

## 龙语输出（可直接发送给 Codex）

<!-- dovahzul-prompt level=L1 -->
```markdown
# 只读审计：占位分支、unwrap 与 Schema 一致性检查

## 一、只读红线
- 【RO-01】本任务为只读。只读的定义：禁止修改受版本控制的文件；禁止修改配置、数据库、容器、远端服务；禁止执行 `git commit`、`git push`、`git checkout`、`git reset`、`git stash`。允许：运行测试与构建（允许生成构建产物和缓存）；在以下路径写文件：`.dovahzul/audit_report.md`、`.dovahzul/audit_ledger.tmp.md`、系统临时目录。
- 已接受决策豁免（禁止报告为缺陷）：
  1. `src/legacy/` 目录下的全部文件，原因：已决定废弃，计划下个版本整体删除。
  2. `tests/` 目录下的 `unwrap()`，原因：测试代码允许 panic。

## 二、审计范围
1. 审计对象：`src/`、`migrations/`。
2. 不审计：`src/legacy/`、`tests/`、`target/`。

## 三、审计维度（逐项执行，每完成一项在临时账本 `.dovahzul/audit_ledger.tmp.md` 标 [x]）
- [ ] R1 占位分支：运行 `git grep -n -E "todo!\(|unimplemented!\(|FIXME" -- src/ ":!src/legacy/"`，登记全部命中行。
- [ ] R2 生产代码 unwrap：运行 `git grep -n -E "\.unwrap\(|\.expect\(" -- src/ ":!src/legacy/"`，按调用上下文登记。
- [ ] R3 Schema 一致性：对比 `migrations/` 的最新建表语句与 `src/models/` 结构体字段名及可空性，登记全部字段差异。
- 如果上下文被压缩，则读取 `.dovahzul/audit_ledger.tmp.md`，跳过已标 [x] 的维度。

## 四、报告
1. 写入 `.dovahzul/audit_report.md`。
2. 每条问题一行，格式：`P0|P1|P2 | 文件:行号 | 问题 | 触发条件 | 参照位置`。
3. 分级定义：P0 = 数据损坏、安全漏洞、生产不可用；P1 = 功能错误或与契约不一致；P2 = 可维护性问题。
4. 禁止报告没有文件:行号证据的问题。
5. 审计结束后删除 `.dovahzul/audit_ledger.tmp.md`。
```
