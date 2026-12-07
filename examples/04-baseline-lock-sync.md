# 示例 4：外部变更基线锁定同步（骨架 D）

## 原始口语需求

> 我刚在 `main` 分支手动提交了一个安全热修复 `a1b2c3d4`，帮我发一段基线同步通知给 Codex，防止它下一轮把我的限流中间件改回去。

## 龙语输出（可直接发送给 Codex）

<!-- dovahzul-prompt level=L1 -->
```markdown
# 基线同步通知（只确认，不执行）

1. 最新基线：分支 `main` @ `a1b2c3d4e5f60718293a4b5c6d7e8f9012345678`。
2. 外部已完成的提交（禁止回退、禁止覆盖）：
   - `a1b2c3d4` fix: enforce rate limit on auth endpoints
3. 禁止回退的能力：
   1. `src/middleware/rate_limit.rs` 中的 `RateLimitLayer` 限流中间件。
   2. `src/main.rs` 路由挂载中的 `.layer(RateLimitLayer::default())`。
4. 如果账本存在，则在账本第 6 节追加一行：`D9 基线更新为 a1b2c3d4，禁止回退以上能力`。
5. 本次只回复一行：`已确认基线 a1b2c3d4`。禁止执行任何其他代码、环境或 git 操作。

- 【BASE-01】当前基线为 `main` @ `a1b2c3d4e5f60718293a4b5c6d7e8f9012345678`。禁止回退以下能力：`RateLimitLayer` 限流中间件与 `src/main.rs` 挂载层。如果 `.dovahzul/baseline_guard.json` 存在，则每个波次结束运行 `python .dovahzul/baseline_guard.py .dovahzul/baseline_guard.json`，退出码必须为 0。
```
