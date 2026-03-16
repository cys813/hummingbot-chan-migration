# Chan Fork Integration Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Selectively copy and refactor the Chan-analysis core from `/home/cys/projects/crypto-quant-system` into `/home/cys/projects/hummingbot-chan-migration` as standalone `chan_core` modules, while preserving behavioral parity for structural analysis and avoiding migration of the original execution/runtime stack.

**Architecture:** Extract only the minimal Chan domain models, structural analysis logic, and incremental update/caching logic into new `chan_core` modules. Then create adapter-ready seams so the migrated logic can later feed the migration repo’s existing execution host without relying on the original `BaseStrategy` runtime model.

**Tech Stack:** Python, pandas, numpy, pytest, selective file migration, parity-style regression tests, refactoring into pure analyzer modules

---

### Task 1: Create `chan_core/models.py` and migrate Chan domain models

**Files:**
- Create: `src/hummingbot_chan/chan_core/models.py`
- Test: `tests/chan_core/test_models.py`
- Source reference: `/home/cys/projects/crypto-quant-system/strategy/chan_theory.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.chan_core.models import Bi, ZhongshuType, ChanConfig


def test_chan_models_expose_expected_defaults():
    bi = Bi(direction="up", start_idx=1, end_idx=2, start_price=1.0, end_price=2.0, high=2.0, low=1.0)
    config = ChanConfig()
    assert bi.direction == "up"
    assert config.min_bars > 0
    assert ZhongshuType.NORMAL.value == "normal"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/chan_core/test_models.py -q`
Expected: FAIL because file/module does not exist yet

**Step 3: Write minimal implementation**

Copy and adapt only the Chan domain enums/dataclasses from the original `strategy/chan_theory.py` into `chan_core/models.py`:
- `BeiliType`
- `BuySellPointType`
- `ZhongshuType`
- `Beili`
- `BuySellPoint`
- `Zhongshu`
- `Bi`
- `Segment`
- `ChanConfig`

Do not import the original file from the old repo. Create local standalone definitions.

**Step 4: Run test to verify it passes**

Run: `pytest tests/chan_core/test_models.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/chan_core/models.py tests/chan_core/test_models.py
git commit -m "feat: add chan core domain models"
```

---

### Task 2: Create `chan_core/analyzer.py` and extract pure structural analysis logic

**Files:**
- Create: `src/hummingbot_chan/chan_core/analyzer.py`
- Test: `tests/chan_core/test_analyzer.py`
- Source reference: `/home/cys/projects/crypto-quant-system/strategy/chan_theory.py`

**Step 1: Write the failing test**

```python
import pandas as pd
from hummingbot_chan.chan_core.analyzer import ChanAnalyzer
from hummingbot_chan.chan_core.models import ChanConfig


def test_analyzer_recognize_fractal_returns_list():
    df = pd.DataFrame({
        "high": [1, 3, 2, 4, 1],
        "low": [0, 1, 0.5, 2, 0.2],
        "close": [0.8, 2.5, 1.2, 3.5, 0.5],
        "volume": [10, 11, 12, 13, 14],
    })
    analyzer = ChanAnalyzer(ChanConfig())
    fractals = analyzer.recognize_fractal(df)
    assert isinstance(fractals, list)
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/chan_core/test_analyzer.py -q`
Expected: FAIL because analyzer does not exist yet

**Step 3: Write minimal implementation**

Extract and refactor from the original `ChanTheoryStrategy` into a pure analyzer class:
- `calculate_macd`
- `recognize_beili`
- `recognize_fractal`
- `recognize_bi`
- `recognize_zhongshu`
- `recognize_segment`
- `generate_buy_sell_points`

Requirements:
- no `BaseStrategy` inheritance
- no `exchange` dependency
- no execution/runtime assumptions
- depend only on `ChanConfig` and dataframe inputs

**Step 4: Run test to verify it passes**

Run: `pytest tests/chan_core/test_analyzer.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/chan_core/analyzer.py tests/chan_core/test_analyzer.py
git commit -m "feat: add standalone chan analyzer"
```

---

### Task 3: Create `chan_core/incremental.py` and migrate incremental engine/cache

**Files:**
- Create: `src/hummingbot_chan/chan_core/incremental.py`
- Test: `tests/chan_core/test_incremental.py`
- Source reference: `/home/cys/projects/crypto-quant-system/strategy/chan_incremental.py`

**Step 1: Write the failing test**

```python
import pandas as pd
from hummingbot_chan.chan_core.analyzer import ChanAnalyzer
from hummingbot_chan.chan_core.incremental import ChanIncrementalEngine
from hummingbot_chan.chan_core.models import ChanConfig


def test_incremental_engine_rejects_non_increasing_index():
    df = pd.DataFrame({
        "high": [1, 2, 3, 4, 5],
        "low": [0, 1, 2, 3, 4],
        "close": [0.5, 1.5, 2.5, 3.5, 4.5],
        "volume": [10, 10, 10, 10, 10],
    })
    engine = ChanIncrementalEngine(ChanAnalyzer(ChanConfig()))
    engine.update(df, 1)
    try:
        engine.update(df, 1)
        assert False
    except ValueError:
        assert True
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/chan_core/test_incremental.py -q`
Expected: FAIL because incremental module does not exist yet

**Step 3: Write minimal implementation**

Refactor and copy from the original incremental module:
- `ChanIncrementalState`
- `ChanStructureStepCache`
- `ChanStructureStateCache`
- `ChanIncrementalEngine`
- `ChanStructureCache`

Update dependencies so this layer uses the new `ChanAnalyzer`, not the original `ChanTheoryStrategy` class.

**Step 4: Run test to verify it passes**

Run: `pytest tests/chan_core/test_incremental.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/chan_core/incremental.py tests/chan_core/test_incremental.py
git commit -m "feat: add chan incremental engine and cache"
```

---

### Task 4: Add parity fixture/data tests for structural outputs

**Files:**
- Create: `tests/chan_core/test_parity_smoke.py`
- Source reference: `/home/cys/projects/crypto-quant-system/strategy/chan_theory.py`
- Source reference: `/home/cys/projects/crypto-quant-system/strategy/chan_incremental.py`

**Step 1: Write the failing test**

Add a parity-style smoke test that:
- loads a small deterministic dataframe fixture,
- runs migrated analyzer methods,
- asserts output shapes/counts are stable and non-empty where expected.

If practical, compare selected structural counts against the original implementation by importing source modules carefully or snapshotting expected values.

**Step 2: Run test to verify it fails**

Run: `pytest tests/chan_core/test_parity_smoke.py -q`
Expected: FAIL until parity expectations are defined and implementation is stable

**Step 3: Write minimal implementation**

Add test fixture data and stable expectations for:
- fractal count
- bi count
- zhongshu count
- buy/sell point presence or count

Keep this a smoke-level parity check, not a giant exhaustive equivalence suite.

**Step 4: Run test to verify it passes**

Run: `pytest tests/chan_core/test_parity_smoke.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/chan_core/test_parity_smoke.py
git commit -m "test: add chan core parity smoke coverage"
```

---

### Task 5: Create `chan_adapter/mapper.py` for signal mapping

**Files:**
- Create: `src/hummingbot_chan/chan_adapter/mapper.py`
- Test: `tests/chan_adapter/test_mapper.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.chan_adapter.mapper import map_buy_sell_points_to_signal
from hummingbot_chan.chan_core.models import BuySellPoint, BuySellPointType


def test_mapper_returns_long_for_recent_buy_point():
    point = BuySellPoint(type=BuySellPointType.FIRST_BUY, idx=10, price=100.0, direction="up")
    signal = map_buy_sell_points_to_signal([point], current_idx=10)
    assert signal is not None
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/chan_adapter/test_mapper.py -q`
Expected: FAIL because mapper does not exist yet

**Step 3: Write minimal implementation**

Add a first-pass mapping layer that converts Chan buy/sell points into the migration repo’s normalized signal semantics.
Keep mapping explicit and small.

**Step 4: Run test to verify it passes**

Run: `pytest tests/chan_adapter/test_mapper.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/chan_adapter/mapper.py tests/chan_adapter/test_mapper.py
git commit -m "feat: add chan adapter signal mapping"
```

---

### Task 6: Create `chan_adapter/signal_provider.py` for internal Chan signal production

**Files:**
- Create: `src/hummingbot_chan/chan_adapter/signal_provider.py`
- Test: `tests/chan_adapter/test_signal_provider.py`

**Step 1: Write the failing test**

```python
import pandas as pd
from hummingbot_chan.chan_adapter.signal_provider import ChanSignalProvider
from hummingbot_chan.chan_core.models import ChanConfig


def test_signal_provider_returns_signal_payload_or_none():
    df = pd.DataFrame({
        "high": [1, 3, 2, 4, 1, 5],
        "low": [0, 1, 0.5, 2, 0.2, 3],
        "close": [0.8, 2.5, 1.2, 3.5, 0.5, 4.0],
        "volume": [10, 11, 12, 13, 14, 15],
    })
    provider = ChanSignalProvider(config=ChanConfig())
    payload = provider.get_signal_from_df(df)
    assert payload is None or hasattr(payload, "signal")
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/chan_adapter/test_signal_provider.py -q`
Expected: FAIL because provider does not exist yet

**Step 3: Write minimal implementation**

Implement a provider that:
- uses `ChanAnalyzer` and/or `ChanStructureCache`,
- maps resulting Chan points into normalized signal outputs,
- remains internal to the migration repo and independent of the original repo runtime.

**Step 4: Run test to verify it passes**

Run: `pytest tests/chan_adapter/test_signal_provider.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/chan_adapter/signal_provider.py tests/chan_adapter/test_signal_provider.py
git commit -m "feat: add internal chan signal provider"
```

---

### Task 7: Add integration-lite test for migrated Chan core -> signal flow

**Files:**
- Create: `tests/integration/test_chan_core_signal_flow.py`

**Step 1: Write the failing test**

Add an integration-lite scenario where:
- dataframe input is fed into migrated Chan core,
- buy/sell points are generated,
- mapper/provider converts them into normalized signal output,
- no original repo execution classes are involved.

**Step 2: Run test to verify it fails**

Run: `pytest tests/integration/test_chan_core_signal_flow.py -q`
Expected: FAIL until end-to-end migrated path is wired

**Step 3: Write minimal implementation**

Use the new `chan_core` + `chan_adapter` modules to make the flow pass.

**Step 4: Run test to verify it passes**

Run: `pytest tests/integration/test_chan_core_signal_flow.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/integration/test_chan_core_signal_flow.py
git commit -m "test: add migrated chan core signal flow integration"
```

---

### Task 8: Update README and run full verification

**Files:**
- Modify: `README.md`

**Step 1: Update README**

Document:
- why the project uses selective Chan core fork instead of whole-repo copy,
- what lives in `chan_core`,
- what lives in `chan_adapter`,
- what is intentionally not copied from the original quant repo.

**Step 2: Run full verification**

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && pytest -q
```

Expected: full suite passes with zero failures

**Step 3: Commit**

```bash
git add README.md
git commit -m "docs: update README for chan core fork integration"
```

---

## Final Verification Checklist

Before claiming fork integration phase 1 is complete, verify with fresh evidence that:
- Chan domain models exist locally in `chan_core/models.py`,
- Chan analysis logic runs without the original `BaseStrategy`,
- incremental cache/engine runs against the new analyzer,
- no original execution/runtime modules were copied into the migration repo,
- parity smoke tests pass,
- migrated Chan output can be mapped into normalized signals inside the migration repo,
- full suite passes from repo root.

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && pytest -q
```

Expected: full suite passes with zero failures
