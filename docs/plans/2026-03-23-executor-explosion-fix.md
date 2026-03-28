# Executor Explosion Fix Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 修复 hummingbot chan 论 14天15m 回测中 executor 数量异常膨胀的问题，避免非新鲜非零信号重复触发 ADD/ENTER。

**Architecture:** 采用“双层收紧”方案：先在 `PositionActionResolver.resolve()` 收紧 fresh actionable 判定，再在 `ChanController` 特征/状态层增加已消费动作或状态跃迁约束，最后用 14天15m 回归测试锁定行为。先测后改，每个改动独立验证。

**Tech Stack:** Python, pytest, hummingbot-chan-migration, ChanController, PositionActionResolver

---

### Task 1: 建立失败回归测试，锁定 executor 膨胀症状

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/position_action_semantics.py`
- Test: `tests/` 下新增与 position action 相关测试文件（按现有结构选择最邻近路径）

**Step 1: Write the failing test**

写一个最小测试，构造“signal_value 持续非零但并非 fresh”的场景，断言 `resolve()` 不应持续返回 `ADD_LONG` / `ADD_SHORT` / `ENTER_LONG` / `ENTER_SHORT`。

```python
def test_non_fresh_nonzero_signal_should_not_keep_triggering_add_or_enter():
    resolver = PositionActionResolver(...)

    first = resolver.resolve(... signal_value=1, is_fresh=True ...)
    second = resolver.resolve(... signal_value=1, is_fresh=False ...)

    assert first in {PositionAction.ENTER_LONG, PositionAction.ADD_LONG}
    assert second not in {
        PositionAction.ENTER_LONG,
        PositionAction.ADD_LONG,
        PositionAction.ENTER_SHORT,
        PositionAction.ADD_SHORT,
    }
```

**Step 2: Run test to verify it fails**

Run: `pytest <new_test_path> -v`
Expected: FAIL，显示当前实现把非 fresh 非零信号仍判为可执行动作。

**Step 3: Write minimal implementation**

先不要改控制器，只在 resolver 层做最小改动，让测试暴露真实缺口。

**Step 4: Run test to verify failure is stable**

Run: `pytest <new_test_path> -v`
Expected: 稳定 FAIL，且失败原因与 fresh actionable 判定有关。

**Step 5: Commit**

```bash
git add <new_test_path>
git commit -m "test: lock non-fresh signal executor regression"
```

### Task 2: 收紧 PositionActionResolver.resolve 判定

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/position_action_semantics.py`
- Test: Task 1 新增测试文件

**Step 1: Write/extend failing test**

补一个 opposite-side / zero-signal / already-consumed 场景，确保新判定不误伤正常首入场。

```python
def test_fresh_actionable_signal_can_still_enter_normally():
    resolver = PositionActionResolver(...)
    action = resolver.resolve(... signal_value=1, is_fresh=True ...)
    assert action == PositionAction.ENTER_LONG
```

**Step 2: Run targeted tests**

Run: `pytest <new_test_path> -v`
Expected: 至少 1 个 FAIL。

**Step 3: Write minimal implementation**

把 `is_fresh_actionable = (signal_value != 0)` 改为显式组合判定，例如：
- `signal_value != 0`
- 当前信号是 fresh / state transition / 未消费
- 满足持仓上下文要求后才允许 ADD/ENTER

只改 resolver，不顺手重构别处。

**Step 4: Run tests to verify**

Run: `pytest <new_test_path> -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/position_action_semantics.py <new_test_path>
git commit -m "fix: tighten fresh actionable signal gating"
```

### Task 3: 在 ChanController 增加状态跃迁/已消费约束

**Files:**
- Modify: `src/hummingbot_chan/hb_strategy_v2/chan_controller.py`
- Test: 新增或扩展 controller 相关测试文件

**Step 1: Write the failing test**

构造连续多个 bar 上 signal_value 不变的场景，断言 `_build_features()` 不应每根 bar 都产出新的可执行特征。

```python
def test_controller_should_not_emit_repeated_actionable_features_for_same_signal_state():
    controller = ChanController(...)
    features1 = controller._build_features(...)
    features2 = controller._build_features(... same signal state ...)
    assert features1["is_fresh_actionable"] is True
    assert features2["is_fresh_actionable"] is False
```

**Step 2: Run test to verify it fails**

Run: `pytest <controller_test_path> -v`
Expected: FAIL

**Step 3: Write minimal implementation**

增加最小状态记录：最近已消费的 signal/action key、最近状态跃迁标记，保证同一结构/同一信号态不会重复触发 actionable。

**Step 4: Run targeted tests**

Run: `pytest <controller_test_path> -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_strategy_v2/chan_controller.py <controller_test_path>
git commit -m "fix: prevent repeated actionable feature emission"
```

### Task 4: 建立 14天15m 回归验证

**Files:**
- Test: 新增集成/回归测试文件（靠近 backtest / controller integration 测试目录）
- Optional Modify: 若已有脚本，可仅新增测试夹具或断言

**Step 1: Write the failing/regression test**

写一个回归测试或脚本化测试，复现 14天15m 场景，断言：
- executor 总量显著低于历史爆炸值（1113/1114）
- `ADD_LONG` / `ADD_SHORT` 分布回落到合理水平
- 不破坏正常 `ENTER_*` 首次触发

```python
def test_14d_15m_backtest_executor_count_no_longer_explodes():
    result = run_backtest(... days=14, timeframe="15m")
    assert result.executor_count < 200
    assert result.action_counts["ADD_LONG"] < 10
    assert result.action_counts["ADD_SHORT"] < 10
```

**Step 2: Run test to verify current behavior**

Run: `pytest <regression_test_path> -v -s`
Expected: 如果能直接复现，应先 FAIL；若耗时过大，则至少输出当前统计并把阈值固定进测试/脚本。

**Step 3: Minimal implementation adjustments if needed**

仅在前两步修复不足以通过回归时，再补最小逻辑，不扩大范围。

**Step 4: Run focused test suite**

Run:
- `pytest <new_test_path> -v`
- `pytest <controller_test_path> -v`
- `pytest <regression_test_path> -v -s`

Expected: PASS

**Step 5: Commit**

```bash
git add <regression_test_path>
git commit -m "test: add 14d 15m executor explosion regression"
```

### Task 5: 全量验证与收尾

**Files:**
- Modify: 仅必要时更新相关 docs / comments

**Step 1: Run targeted verification**

Run:
```bash
pytest tests -k "position_action or chan_controller or executor or backtest" -v
```

Expected: 相关测试全部通过。

**Step 2: Run any existing project-specific smoke checks**

Run: 使用仓库现有最接近的回测/烟测命令，验证修复未破坏正常流程。

**Step 3: Inspect git diff**

Run:
```bash
git status --short
git diff --stat
```

Expected: 只包含本次修复相关文件。

**Step 4: Final commit**

```bash
git add -A
git commit -m "fix: stop repeated executor creation on stale chan signals"
```

**Step 5: Prepare handoff note**

记录：根因、修复点、测试证据、剩余风险（如阈值仍需真实市场数据校准）。
