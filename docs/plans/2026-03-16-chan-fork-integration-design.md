# Chan Fork Integration Design

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Integrate the Chan strategy core from `/home/cys/projects/crypto-quant-system` into `/home/cys/projects/hummingbot-chan-migration` by copying and refactoring only the minimal Chan-analysis code needed for signal generation, while avoiding wholesale migration of the original system’s execution/runtime layers.

**Architecture:** Treat the original quant system as the source repository for Chan-analysis logic and the migration repository as the new long-term execution host. The integration approach is a selective fork: extract and refactor Chan domain models, structural analysis logic, and incremental update/caching code into new `chan_core` modules inside the migration repo. Do not copy the original strategy runtime, exchange execution, backtest, storage, or runner infrastructure.

**Tech Stack:** Python, dataclasses/enums, pandas/numpy-based structural analysis, pytest, selective file migration, refactoring into Hummingbot-host-compatible modules

---

## 1. Why This Is a Fork Integration, Not a Bridge Extension

The file-based bridge introduced in phase 5 is still valuable, but the user has explicitly chosen a different long-term direction:
- copy the relevant Chan files into the Hummingbot migration repository,
- integrate there,
- and let the new repository diverge into its own execution-oriented evolution path.

This is no longer just an external signal-ingestion problem.
It is now a **selective source-code fork problem**.

The critical architectural risk is over-copying. The original quant system is a full-stack trading project with:
- strategy logic,
- execution core,
- storage,
- monitors,
- notifiers,
- runners,
- backtests,
- optimizers.

Only a small subset should be migrated.

---

## 2. Source Repository Assessment

Repository inspected:
- `/home/cys/projects/crypto-quant-system`

Most relevant source files identified:
- `strategy/chan_theory.py`
- `strategy/chan_incremental.py`
- `strategy/base_strategy.py`

### Key findings

#### `strategy/chan_theory.py`
Contains the highest-value code for migration:
- Chan domain data structures,
- structural recognition logic,
- buy/sell point generation,
- MACD/backdivergence logic.

However, its `ChanTheoryStrategy` class is still wrapped in the original strategy runtime model via inheritance from `BaseStrategy`.

#### `strategy/chan_incremental.py`
Contains valuable incremental update/caching logic with relatively light execution coupling.
This file is highly reusable if refactored to depend on a standalone Chan analyzer rather than the original strategy class.

#### `strategy/base_strategy.py`
Should **not** be copied as a base dependency.
It contains original-repo runtime assumptions:
- exchange binding,
- order execution,
- stop-loss / take-profit handling,
- backtest and tick loop behavior.

Only the general idea of signal semantics may be referenced, but the file itself should not be imported or copied as a foundational dependency in the migration repo.

---

## 3. Migration Goals

### Primary goals
- Copy only the Chan-analysis core into the migration repo
- Refactor it out of original `BaseStrategy` inheritance
- Preserve the existing execution host architecture in `hummingbot-chan-migration`
- Create a clean seam where Chan core produces structured signal intent for the migration repo’s controller/signal flow
- Preserve testability and future divergence within the migration repo

### Non-goals
- Do not copy original execution core
- Do not copy runner scripts
- Do not copy notifier/monitor/storage layers
- Do not copy backtest/optimization/evolution infrastructure
- Do not recreate the original monolithic project shape inside the new repo

---

## 4. Recommended New Module Layout in the Migration Repo

### Proposed target structure

```text
src/hummingbot_chan/
  chan_core/
    models.py
    analyzer.py
    incremental.py
  chan_adapter/
    signal_provider.py
    mapper.py
```

### Module responsibilities

#### `chan_core/models.py`
Holds forked Chan domain models and enums extracted from the original repo.

#### `chan_core/analyzer.py`
Holds structural analysis logic previously embedded in `ChanTheoryStrategy`.
This should become a pure analyzer object, not a strategy host.

#### `chan_core/incremental.py`
Holds incremental update and caching logic refactored from `strategy/chan_incremental.py`.

#### `chan_adapter/signal_provider.py`
Bridges the Chan core output into the migration repo’s signal-engine/controller path.

#### `chan_adapter/mapper.py`
Maps Chan buy/sell points or structural states into normalized signal actions expected by the existing migration architecture.

---

## 5. What to Copy from the Original Repo

## 5.1 Copy into `chan_core/models.py`

From `strategy/chan_theory.py`, migrate and preserve:
- `BeiliType`
- `BuySellPointType`
- `ZhongshuType`
- `Beili`
- `BuySellPoint`
- `Zhongshu`
- `Bi`
- `Segment`
- `ChanConfig`

These are domain-level structures and should remain cleanly separated from execution/runtime layers.

---

## 5.2 Copy into `chan_core/analyzer.py`

Refactor the following methods from `ChanTheoryStrategy` into a pure analyzer class or functional module:
- `calculate_macd`
- `recognize_beili`
- `recognize_fractal`
- `recognize_bi`
- `recognize_zhongshu`
- `recognize_segment`
- `generate_buy_sell_points`

### Important refactor rule
Do **not** keep the new analyzer as a subclass of the original `BaseStrategy` model.
Instead, create something like:
- `ChanAnalyzer`

It should operate on dataframes and config only.

---

## 5.3 Copy into `chan_core/incremental.py`

Refactor from `strategy/chan_incremental.py`:
- `ChanIncrementalState`
- `ChanStructureStepCache`
- `ChanStructureStateCache`
- `ChanIncrementalEngine`
- `ChanStructureCache`

### Required change
Update dependencies so this incremental layer depends on the new standalone analyzer, not on the original `ChanTheoryStrategy` host class.

---

## 6. What Not to Copy

The following should remain in the original repo and not be migrated into the new repo as-is:

### Execution/runtime infrastructure
- `execution/core.py`
- `execution/audit.py`
- `risk/manager.py`
- `ccxt_exchange.py`
- `main.py`
- `run.py`
- `run_chan_okx_multi.py`
- `run_on_okx.py`

### Storage / monitoring / notification
- `data/storage.py`
- `monitor/*`
- `notify/*`
- `delivery/*`

### Research / backtest / optimizer infrastructure
- `backtest/*`
- `evolution/*`
- `*_optimizer.py`
- `run_*optimization*.py`
- verification/reporting scripts

### Why these are excluded
The migration repo already has its own execution-host direction. Copying these would create architectural duplication and long-term maintenance pain.

---

## 7. Expected Refactoring Changes

This migration is not a blind file copy. Some source code must be structurally rewritten.

## 7.1 Remove original `BaseStrategy` inheritance
The migrated Chan core must not depend on:
- `exchange`
- `position`
- `execute_order`
- original `Signal` enum
- original `on_tick` loop

## 7.2 Replace old signal semantics with adapter mapping
The original `generate_signals()` style should not remain the primary interface.
Instead:
- Chan core should produce structural artifacts and/or buy/sell points,
- adapter layer should map them into the migration repo’s signal semantics.

## 7.3 Preserve pure-analysis behavior
Where possible, migrated logic should accept:
- dataframe input,
- config,
- optional cached state,

and return:
- structural objects,
- recognized points,
- derived signal intent.

---

## 8. Proposed Migration Sequence

### Step 1
Create `chan_core/models.py` and copy domain enums/dataclasses.

### Step 2
Create `chan_core/analyzer.py` and migrate structural recognition logic into a pure analyzer.

### Step 3
Create `chan_core/incremental.py` and refactor incremental engine/caches to use the new analyzer.

### Step 4
Add `chan_adapter/mapper.py` to map buy/sell points or latest structure into normalized signal outputs.

### Step 5
Add `chan_adapter/signal_provider.py` so the existing migration repo can consume Chan-derived signals internally instead of only via external file bridge.

### Step 6
Add parity-style tests to compare original vs migrated analysis outputs on the same sample dataframe.

---

## 9. Validation Strategy

### Required validation principle
Do not trust that copied code remains behaviorally equivalent after refactor.

### Recommended validation levels

#### 1. Domain model parity
Ensure migrated models preserve the fields and semantics used by the source algorithm.

#### 2. Structural analysis parity
On the same historical dataframe, compare:
- recognized fractals,
- recognized bis,
- recognized zhongshu,
- buy/sell points.

#### 3. Incremental parity
For incremental updates, compare selected checkpoints between the original and migrated engine.

#### 4. Execution-host integration sanity
Validate that migrated Chan output can feed the migration repo’s signal/controller path without reviving old execution/runtime dependencies.

---

## 10. Risks and Mitigations

### Risk 1: Hidden dependency on original strategy runtime
**Mitigation:** isolate the analyzer and remove `BaseStrategy` inheritance early.

### Risk 2: Over-copying original infrastructure
**Mitigation:** limit migration to `chan_core` + adapter seam only.

### Risk 3: Behavioral drift after refactor
**Mitigation:** add parity-style tests using real sample dataframes.

### Risk 4: New repo ends up with two competing strategy abstractions
**Mitigation:** keep Chan core purely analytical and let existing migration repo controller remain the execution host.

---

## 11. Acceptance Criteria

This fork integration design is considered correct when implementation can satisfy the following:
- Chan domain models are migrated into `chan_core` cleanly,
- Chan analysis logic runs without original `BaseStrategy` inheritance,
- incremental caching logic works against the new analyzer,
- no original execution/storage/runtime layers are copied into the migration repo,
- parity tests can compare original and migrated outputs on the same data,
- migrated Chan output can be integrated into the migration repo without architectural regression.

---

## 12. Recommendation

Proceed with a **minimal selective fork**, not a wholesale repository copy.

The first implementation target should be:
- `chan_core/models.py`
- `chan_core/analyzer.py`
- `chan_core/incremental.py`

Only after those are stable should adapter integration begin.
