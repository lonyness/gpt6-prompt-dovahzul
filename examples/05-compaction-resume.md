# 示例 5：压缩后续跑与越界纠偏（骨架 E + 骨架 F）

## 原始口语需求

> Codex 上下文压缩后忘记进度了，怎么让它续跑？另外如果它刚才顺手改了 `migrations/001.sql`，怎么让它立刻止损回退？

## 压缩后续跑短句（骨架 E）

<!-- dovahzul-prompt level=L0 -->
```markdown
继续任务。执行顺序：
1. 读取 `.dovahzul/TASK_LEDGER.md` 全文。
2. 执行账本第 0 节「恢复协议」的全部步骤。
3. 输出恢复自检 4 行（RESUME / DONE / LAST_COMMIT / NEXT）。
4. 从 CURRENT 指向的项继续。
禁止重新规划。禁止重做已标 [x] 且有对应提交的项。禁止修改账本第 1–4 节。
```

## 越界纠偏止损指令（骨架 F）

<!-- dovahzul-prompt level=L1 -->
```markdown
# 立即停止当前动作，执行纠偏

1. 停止当前任务项。不要提交任何新改动。
2. 运行 `git status --short` 和 `git diff --stat a1b2c3d4`，输出结果。
3. 以下改动越界，必须撤销：
   1. 对 `migrations/001.sql` 的全部修改（违反【SCOPE-01】）。
   2. 对 `Cargo.toml` 依赖版本的升级（违反明确不做第 3 条）。
4. 撤销方式：`git checkout a1b2c3d4 -- migrations/001.sql Cargo.toml`。禁止 `git reset --hard`。
5. 在账本第 6 节追加：`D4 纠偏：撤销 migrations/001.sql 与 Cargo.toml 越界改动，原因：违反 SCOPE-01`。
6. 重新读取账本第 0–4 节。
7. 输出恢复自检 4 行，然后从 CURRENT 继续。
```
