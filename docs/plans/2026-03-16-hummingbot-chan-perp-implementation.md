# Hummingbot Chan Perpetual Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Hummingbot-native single-symbol perpetual futures strategy skeleton with replaceable signal-engine interface, position/execution state management, and basic risk controls, while keeping the original quant system independent.

**Architecture:** Implement a thin native strategy shell with Hummingbot lifecycle integration, stub signal provider, action resolver with reverse-signal close-only policy, execution adapter, risk manager, and explicit state models. The design favors testability and future Chan integration.

**Tech Stack:** Python, Hummingbot strategy framework, pytest, Git

---

## Prerequisites

Ensure Hummingbot development environment is set up. Check Hummingbot documentation for local development setup.

---

### Task 1: Create Repository Structure

**Files:**
- Create: `src/hummingbot_chan/strategy/__init__.py`
- Create: `src/hummingbot_chan/signal_engine/__init__.py`
- Create: `src/hummingbot_chan/decision/__init__.py`
- Create: `src/hummingbot_chan/execution/__init__.py`
- Create: `src/hummingbot_chan/risk/__init__.py`
- Create: `src/hummingbot_chan/state/__init__.py`
- Create: `src/hummingbot_chan/logging/__init__.py`

**Step 1: Create directory structure**

Create all directories:
```bash
mkdir -p src/hummingbot_chan/{strategy,signal_engine,decision,execution,risk,state,logging}
touch src/hummingbot_chan/__init__.py
touch src/hummingbot_chan/{strategy,signal_engine,decision,execution,risk,state,logging}/__init__.py
```

**Step 2: Verify structure**

Run: `ls -la src/hummingbot_chan/`
Expected: All subdirectories and `__init__.py` files present.

**Step 3: Commit**

```bash
git add src/
git commit -m "feat: scaffold repository structure"
```

---

### Task 2: Define Signal Interface and Enums

**Files:**
- Create: `src/hummingbot_chan/strategy/config.py`
- Create: `src/hummingbot_chan/signal_engine/base.py`
- Test: `tests/signal_engine/test_base.py`

**Step 1: Write failing test for signal enums**

`tests/signal_engine/test_base.py`:
```python
from hummingbot_chan.signal_engine.base import Signal, SignalPayload

def test_signal_enum_values():
    assert Signal.LONG.value == "LONG"
    assert Signal.SHORT.value == "SHORT"
    assert Signal.FLAT.value == "FLAT"
    assert Signal.HOLD.value == "HOLD"

def test_signal_payload_creation():
    payload = SignalPayload(
        symbol="BTC-USDT",
        timestamp=1234567890,
        signal=Signal.LONG,
        reason="test signal"
    )
    assert payload.symbol == "BTC-USDT"
    assert payload.signal == Signal.LONG
    assert payload.reason == "test signal"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/signal_engine/test_base.py -v`
Expected: ModuleNotFoundError for `hummingbot_chan.signal_engine.base`

**Step 3: Implement signal enums and base classes**

`src/hummingbot_chan/signal_engine/base.py`:
```python
from enum import Enum
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

class Signal(Enum):
    LONG = "LONG"
    SHORT = "SHORT"
    FLAT = "FLAT"
    HOLD = "HOLD"

@dataclass
class SignalPayload:
    symbol: str
    timestamp: datetime
    signal: Signal
    reason: str
    confidence: Optional[float] = None
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/signal_engine/test_base.py -v`
Expected: All tests pass (2 passed).

**Step 5: Commit**

```bash
git add src/hummingbot_chan/signal_engine/base.py tests/signal_engine/test_base.py
git commit -m "feat: define signal interface and enums"
```

---

### Task 3: Implement Stub Signal Provider

**Files:**
- Create: `src/hummingbot_chan/signal_engine/stub.py`
- Test: `tests/signal_engine/test_stub.py`

**Step 1: Write failing test for stub signal provider**

`tests/signal_engine/test_stub.py`:
```python
from hummingbot_chan.signal_engine.stub import StubSignalProvider
from hummingbot_chan.signal_engine.base import Signal

def test_stub_provider_returns_configured_signal():
    provider = StubSignalProvider(symbol="BTC-USDT", fixed_signal=Signal.LONG)
    payload = provider.get_signal()
    assert payload.symbol == "BTC-USDT"
    assert payload.signal == Signal.LONG
    assert payload.reason == "stub"

def test_stub_provider_cycles_through_signals():
    provider = StubSignalProvider(
        symbol="BTC-USDT",
        cycle_signals=[Signal.LONG, Signal.SHORT, Signal.FLAT]
    )
    signals = [provider.get_signal().signal for _ in range(3)]
    assert signals == [Signal.LONG, Signal.SHORT, Signal.FLAT]
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/signal_engine/test_stub.py -v`
Expected: ModuleNotFoundError for `hummingbot_chan.signal_engine.stub`

**Step 3: Implement stub signal provider**

`src/hummingbot_chan/signal_engine/stub.py`:
```python
from datetime import datetime
from typing import Optional, List
from .base import SignalPayload, Signal

class StubSignalProvider:
    """
    Stub implementation of signal provider for phase 1 testing.
    Can return a fixed signal or cycle through a list.
    Does not place orders; only expresses directional intent.
    """
    def __init__(
        self,
        symbol: str,
        fixed_signal: Optional[Signal] = None,
        cycle_signals: Optional[List[Signal]] = None
    ):
        self.symbol = symbol
        self.fixed_signal = fixed_signal
        self.cycle_signals = cycle_signals or []
        self._cycle_index = 0

    def get_signal(self) -> SignalPayload:
        now = datetime.utcnow()
        if self.cycle_signals:
            signal = self.cycle_signals[self._cycle_index % len(self.cycle_signals)]
            self._cycle_index += 1
        else:
            signal = self.fixed_signal or Signal.HOLD
        return SignalPayload(
            symbol=self.symbol,
            timestamp=now,
            signal=signal,
            reason="stub"
        )
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/signal_engine/test_stub.py -v`
Expected: All tests pass (4 passed).

**Step 5: Commit**

```bash
git add src/hummingbot_chan/signal_engine/stub.py tests/signal_engine/test_stub.py
git commit -m "feat: implement stub signal provider"
```

---

### Task 4: Define State Models

**Files:**
- Create: `src/hummingbot_chan/state/models.py`
- Test: `tests/state/test_models.py`

**Step 1: Write failing test for state models**

`tests/state/test_models.py`:
```python
from hummingbot_chan.state.models import (
    SignalState, PositionState, OrderState, StrategyRuntimeState,
    PositionSide
)

def test_signal_state_creation():
    state = SignalState(
        last_signal="LONG",
        signal_timestamp=1234567890,
        reason="test"
    )
    assert state.last_signal == "LONG"

def test_position_state_defaults_to_flat():
    state = PositionState(symbol="BTC-USDT")
    assert state.side == PositionSide.FLAT
    assert state.size == 0.0

def test_order_state_tracking():
    state = OrderState()
    assert state.pending_open_order_id is None
    assert state.pending_close_order_id is None

def test_strategy_runtime_state_creation():
    state = StrategyRuntimeState(symbol="BTC-USDT")
    assert state.symbol == "BTC-USDT"
    assert state.status == "INITIALIZED"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/state/test_models.py -v`
Expected: ModuleNotFoundError for `hummingbot_chan.state.models`

**Step 3: Implement state models**

`src/hummingbot_chan/state/models.py`:
```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

class PositionSide:
    LONG = "LONG"
    SHORT = "SHORT"
    FLAT = "FLAT"

@dataclass
class SignalState:
    last_signal: str
    signal_timestamp: int
    reason: str

@dataclass
class PositionState:
    symbol: str
    side: str = PositionSide.FLAT
    size: float = 0.0
    entry_price: Optional[float] = None
    leverage: Optional[int] = None

@dataclass
class OrderState:
    pending_open_order_id: Optional[str] = None
    pending_close_order_id: Optional[str] = None
    last_action: Optional[str] = None
    last_action_timestamp: Optional[int] = None

@dataclass
class StrategyRuntimeState:
    symbol: str
    status: str = "INITIALIZED"
    cooldown_until: Optional[int] = None
    last_error: Optional[str] = None
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/state/test_models.py -v`
Expected: All tests pass (4 passed).

**Step 5: Commit**

```bash
git add src/hummingbot_chan/state/models.py tests/state/test_models.py
git commit -m "feat: define state models"
```

---

### Task 5: Implement State Store

**Files:**
- Create: `src/hummingbot_chan/state/store.py`
- Test: `tests/state/test_store.py`

**Step 1: Write failing test for state store**

`tests/state/test_store.py`:
```python
from hummingbot_chan.state.store import StateStore
from hummingbot_chan.state.models import SignalState, PositionState

def test_state_store_initialization():
    store = StateStore()
    assert store.get_signal_state() is None
    assert store.get_position_state() is None

def test_state_store_save_and_retrieve():
    store = StateStore()
    signal_state = SignalState(last_signal="LONG", signal_timestamp=123, reason="test")
    store.save_signal_state(signal_state)
    retrieved = store.get_signal_state()
    assert retrieved.last_signal == "LONG"

def test_position_state_update():
    store = StateStore()
    pos_state = PositionState(symbol="BTC-USDT", side="LONG", size=1.5)
    store.save_position_state(pos_state)
    assert store.get_position_state().side == "LONG"
    assert store.get_position_state().size == 1.5
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/state/test_store.py -v`
Expected: ModuleNotFoundError for `hummingbot_chan.state.store`

**Step 3: Implement state store**

`src/hummingbot_chan/state/store.py`:
```python
from typing import Optional
from .models import SignalState, PositionState, OrderState, StrategyRuntimeState

class StateStore:
    """
    Central store for strategy state. Keeps state in memory.
    In future could be extended for persistence or snapshotting.
    """
    def __init__(self):
        self._signal_state: Optional[SignalState] = None
        self._position_state: Optional[PositionState] = None
        self._order_state: Optional[OrderState] = None
        self._runtime_state: Optional[StrategyRuntimeState] = None

    def save_signal_state(self, state: SignalState):
        self._signal_state = state

    def get_signal_state(self) -> Optional[SignalState]:
        return self._signal_state

    def save_position_state(self, state: PositionState):
        self._position_state = state

    def get_position_state(self) -> Optional[PositionState]:
        return self._position_state

    def save_order_state(self, state: OrderState):
        self._order_state = state

    def get_order_state(self) -> Optional[OrderState]:
        return self._order_state

    def save_runtime_state(self, state: StrategyRuntimeState):
        self._runtime_state = state

    def get_runtime_state(self) -> Optional[StrategyRuntimeState]:
        return self._runtime_state
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/state/test_store.py -v`
Expected: All tests pass (3 passed).

**Step 5: Commit**

```bash
git add src/hummingbot_chan/state/store.py tests/state/test_store.py
git commit -m "feat: implement state store"
```

---

### Task 6: Implement Action Resolver with Reverse-Signal Close-Only Policy

**Files:**
- Create: `src/hummingbot_chan/decision/action_resolver.py`
- Test: `tests/decision/test_action_resolver.py`

**Step 1: Write failing test for action resolver**

`tests/decision/test_action_resolver.py`:
```python
from hummingbot_chan.decision.action_resolver import ActionResolver
from hummingbot_chan.signal_engine.base import Signal
from hummingbot_chan.state.models import PositionState, PositionSide

def test_resolver_open_long_from_flat():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.FLAT)
    signal = Signal.LONG
    action = resolver.resolve(signal, pos_state)
    assert action == "OPEN_LONG"

def test_resolver_open_short_from_flat():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.FLAT)
    signal = Signal.SHORT
    action = resolver.resolve(signal, pos_state)
    assert action == "OPEN_SHORT"

def test_resolver_close_on_reverse_signal_long_to_short():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.LONG, size=1.0)
    signal = Signal.SHORT
    action = resolver.resolve(signal, pos_state)
    assert action == "CLOSE_POSITION"

def test_resolver_close_on_reverse_signal_short_to_long():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.SHORT, size=1.0)
    signal = Signal.LONG
    action = resolver.resolve(signal, pos_state)
    assert action == "CLOSE_POSITION"

def test_resolver_close_on_flat_signal():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.LONG, size=1.0)
    signal = Signal.FLAT
    action = resolver.resolve(signal, pos_state)
    assert action == "CLOSE_POSITION"

def test_resolver_no_action_on_hold_when_flat():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.FLAT)
    signal = Signal.HOLD
    action = resolver.resolve(signal, pos_state)
    assert action == "NO_ACTION"

def test_resolver_no_action_on_hold_when_positioned():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.LONG, size=1.0)
    signal = Signal.HOLD
    action = resolver.resolve(signal, pos_state)
    assert action == "NO_ACTION"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/decision/test_action_resolver.py -v`
Expected: ModuleNotFoundError for `hummingbot_chan.decision.action_resolver`

**Step 3: Implement action resolver**

`src/hummingbot_chan/decision/action_resolver.py`:
```python
from hummingbot_chan.signal_engine.base import Signal

class ActionResolver:
    """
    Resolves target action based on signal and current position state.
    Enforces the phase-1 policy: reverse signals close position only, no auto-flip.
    """
    def resolve(self, signal: Signal, position_state) -> str:
        side = position_state.side
        size = position_state.size

        if signal in (Signal.LONG, Signal.SHORT):
            if side == "FLAT" or size == 0:
                return f"OPEN_{signal.value}"
            elif side == "LONG" and signal == Signal.SHORT:
                return "CLOSE_POSITION"
            elif side == "SHORT" and signal == Signal.LONG:
                return "CLOSE_POSITION"
            else:
                # Same direction signal while positioned -> no action
                return "NO_ACTION"
        elif signal == Signal.FLAT:
            if side != "FLAT" and size > 0:
                return "CLOSE_POSITION"
            else:
                return "NO_ACTION"
        elif signal == Signal.HOLD:
            return "NO_ACTION"
        return "NO_ACTION"
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/decision/test_action_resolver.py -v`
Expected: All tests pass (7 passed).

**Step 5: Commit**

```bash
git add src/hummingbot_chan/decision/action_resolver.py tests/decision/test_action_resolver.py
git commit -m "feat: implement action resolver with reverse-signal close-only policy"
```

---

### Task 7: Implement Risk Manager

**Files:**
- Create: `src/hummingbot_chan/risk/risk_manager.py`
- Test: `tests/risk/test_risk_manager.py`

**Step 1: Write failing test for risk manager**

`tests/risk/test_risk_manager.py`:
```python
from hummingbot_chan.risk.risk_manager import RiskManager, RiskConfig

def test_risk_manager_allows_action_under_limits():
    config = RiskConfig(
        max_position_size=10.0,
        leverage_limit=5,
        min_action_interval_seconds=1
    )
    manager = RiskManager(config=config)
    manager.record_last_action()
    allowed, reason = manager.can_execute("OPEN_LONG", 1.0, 3)
    assert allowed is True
    assert reason is None

def test_risk_manager_rejects_exceeding_position_size():
    config = RiskConfig(
        max_position_size=5.0,
        leverage_limit=5,
        min_action_interval_seconds=1
    )
    manager = RiskManager(config=config)
    manager.record_last_action()
    allowed, reason = manager.can_execute("OPEN_LONG", 10.0, 3)
    assert allowed is False
    assert "position size" in reason.lower()

def test_risk_manager_rejects_cooldown_active():
    config = RiskConfig(
        max_position_size=10.0,
        leverage_limit=5,
        min_action_interval_seconds=60
    )
    manager = RiskManager(config=config)
    manager.record_last_action()
    allowed, reason = manager.can_execute("OPEN_LONG", 1.0, 3)
    assert allowed is False
    assert "cooldown" in reason.lower()
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/risk/test_risk_manager.py -v`
Expected: ModuleNotFoundError for `hummingbot_chan.risk.risk_manager`

**Step 3: Implement risk manager**

`src/hummingbot_chan/risk/risk_manager.py`:
```python
import time
from dataclasses import dataclass
from typing import Optional, Tuple

@dataclass
class RiskConfig:
    max_position_size: float
    leverage_limit: int
    min_action_interval_seconds: int = 1

class RiskManager:
    """
    Enforces phase-1 risk controls: position cap, leverage bound, action cooldown.
    Can reject execution even when resolver approves an action.
    """
    def __init__(self, config: RiskConfig):
        self.config = config
        self._last_action_time: Optional[float] = None

    def can_execute(self, action: str, size: float, leverage: int) -> Tuple[bool, Optional[str]]:
        now = time.time()

        # Cooldown check
        if self._last_action_time is not None:
            elapsed = now - self._last_action_time
            if elapsed < self.config.min_action_interval_seconds:
                return False, f"cooldown active: {self.config.min_action_interval_seconds - elapsed:.1f}s remaining"

        # Position size check (only for opens)
        if action.startswith("OPEN_"):
            if size > self.config.max_position_size:
                return False, f"position size {size} exceeds max {self.config.max_position_size}"

        # Leverage check (only for positions)
        if "OPEN" in action or "CLOSE" in action:
            if leverage > self.config.leverage_limit:
                return False, f"leverage {leverage} exceeds limit {self.config.leverage_limit}"

        return True, None

    def record_last_action(self):
        self._last_action_time = time.time()
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/risk/test_risk_manager.py -v`
Expected: All tests pass (3 passed).

**Step 5: Commit**

```bash
git add src/hummingbot_chan/risk/risk_manager.py tests/risk/test_risk_manager.py
git commit -m "feat: implement risk manager with cooldown and position caps"
```

---

### Task 8: Implement Execution Adapter

**Files:**
- Create: `src/hummingbot_chan/execution/executor.py`
- Create: `src/hummingbot_chan/execution/order_policy.py`
- Test: `tests/execution/test_executor.py`

**Step 1: Write failing test for executor**

`tests/execution/test_executor.py`:
```python
from hummingbot_chan.execution.executor import Executor
from hummingbot_chan.execution.order_policy import OrderPolicy

def test_executor_maps_open_long_to_buy():
    policy = OrderPolicy(symbol="BTC-USDT", connector_name="binance_perpetual")
    executor = Executor(policy=policy)
    intent = executor.prepare_order("OPEN_LONG", size=1.0, price=50000.0)
    assert intent["side"] == "BUY"
    assert intent["type"] == "MARKET"
    assert intent["amount"] == 1.0

def test_executor_maps_open_short_to_sell():
    policy = OrderPolicy(symbol="BTC-USDT", connector_name="binance_perpetual")
    executor = Executor(policy=policy)
    intent = executor.prepare_order("OPEN_SHORT", size=1.0, price=50000.0)
    assert intent["side"] == "SELL"
    assert intent["type"] == "MARKET"

def test_executor_close_position_sets_reduce_only():
    policy = OrderPolicy(symbol="BTC-USDT", connector_name="binance_perpetual")
    executor = Executor(policy=policy)
    intent = executor.prepare_order("CLOSE_POSITION", size=1.0, price=50000.0, is_close=True)
    assert intent["reduce_only"] is True
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/execution/test_executor.py -v`
Expected: ModuleNotFoundError for `hummingbot_chan.execution.executor`

**Step 3: Implement order policy**

`src/hummingbot_chan/execution/order_policy.py`:
```python
from dataclasses import dataclass

@dataclass
class OrderPolicy:
    symbol: str
    connector_name: str
    order_type: str = "MARKET"
    time_in_force: str = "IOC"
```

**Step 4: Implement executor**

`src/hummingbot_chan/execution/executor.py`:
```python
from typing import Dict, Any
from .order_policy import OrderPolicy

class Executor:
    """
    Converts normalized action into exchange-facing order instructions.
    Maps OPEN_LONG/SHORT/CLOSE to Hummingbot order parameters.
    """
    def __init__(self, policy: OrderPolicy):
        self.policy = policy

    def prepare_order(self, action: str, size: float, price: float = None, is_close: bool = False) -> Dict[str, Any]:
        order_type = self.policy.order_type
        side = self._map_action_to_side(action, is_close)
        reduce_only = is_close or action == "CLOSE_POSITION"

        intent = {
            "symbol": self.policy.symbol,
            "connector_name": self.policy.connector_name,
            "side": side,
            "type": order_type,
            "amount": size,
            "reduce_only": reduce_only,
        }
        if price is not None and order_type == "LIMIT":
            intent["price"] = price
        return intent

    def _map_action_to_side(self, action: str, is_close: bool) -> str:
        if action == "OPEN_LONG":
            return "BUY"
        elif action == "OPEN_SHORT":
            return "SELL"
        elif action == "CLOSE_POSITION":
            # For close, side depends on current position; caller provides is_close flag
            # In full integration, we'd query position side; here we rely on context
            return "BUY" if is_close else "SELL"
        else:
            raise ValueError(f"Unsupported action: {action}")
```

**Step 5: Run test to verify it passes**

Run: `pytest tests/execution/test_executor.py -v`
Expected: All tests pass (3 passed).

**Step 6: Commit**

```bash
git add src/hummingbot_chan/execution/executor.py src/hummingbot_chan/execution/order_policy.py tests/execution/test_executor.py
git commit -m "feat: implement execution adapter mapping actions to orders"
```

---

### Task 9: Create Strategy Entrypoint Skeleton

**Files:**
- Create: `src/hummingbot_chan/strategy/chan_perp_strategy.py`
- Create: `src/hummingbot_chan/strategy/config.py`
- Test: `tests/strategy/test_chan_perp_strategy.py`

**Step 1: Write failing test for strategy entrypoint**

`tests/strategy/test_chan_perp_strategy.py`:
```python
from hummingbot_chan.strategy.chan_perp_strategy import ChanPerpStrategy
from hummingbot_chan.strategy.config import StrategyConfig

def test_strategy_initialization():
    config = StrategyConfig(
        connector_name="binance_perpetual",
        symbol="BTC-USDT",
        leverage=3
    )
    strategy = ChanPerpStrategy(config=config)
    assert strategy.config.symbol == "BTC-USDT"
    assert strategy.config.leverage == 3
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/strategy/test_chan_perp_strategy.py -v`
Expected: ModuleNotFoundError for `hummingbot_chan.strategy.chan_perp_strategy`

**Step 3: Implement config dataclass**

`src/hummingbot_chan/strategy/config.py`:
```python
from dataclasses import dataclass

@dataclass
class StrategyConfig:
    connector_name: str
    symbol: str
    leverage: int = 1
    position_size: float = 1.0
```

**Step 4: Implement strategy skeleton**

`src/hummingbot_chan/strategy/chan_perp_strategy.py`:
```python
from typing import Optional
from hummingbot_chan.strategy.config import StrategyConfig
from hummingbot_chan.signal_engine.base import SignalPayload
from hummingbot_chan.signal_engine.stub import StubSignalProvider
from hummingbot_chan.state.store import StateStore
from hummingbot_chan.state.models import PositionState, PositionSide
from hummingbot_chan.decision.action_resolver import ActionResolver
from hummingbot_chan.execution.executor import Executor, OrderPolicy
from hummingbot_chan.risk.risk_manager import RiskManager, RiskConfig

class ChanPerpStrategy:
    """
    Hummingbot-native strategy entrypoint.
    Lifecycle: initialize -> on_tick -> on_signal -> decide -> execute.
    Phase 1 uses StubSignalProvider.
    """
    def __init__(self, config: StrategyConfig):
        self.config = config
        self.state_store = StateStore()
        self.signal_provider = StubSignalProvider(symbol=config.symbol, fixed_signal=None)
        self.action_resolver = ActionResolver()
        self.risk_manager = RiskManager(config=RiskConfig(
            max_position_size=config.position_size,
            leverage_limit=config.leverage,
            min_action_interval_seconds=1
        ))
        self.executor = Executor(policy=OrderPolicy(
            symbol=config.symbol,
            connector_name=config.connector_name
        ))
        self._current_action: Optional[str] = None

    def on_tick(self):
        """
        Called by Hummingbot on each tick.
        Orchestrates signal -> decision -> execution pipeline.
        """
        signal_payload = self.signal_provider.get_signal()
        self.state_store.save_signal_state(signal_payload)

        position_state = self.state_store.get_position_state()
        if position_state is None:
            position_state = PositionState(symbol=self.config.symbol)
            self.state_store.save_position_state(position_state)

        action = self.action_resolver.resolve(signal_payload.signal, position_state)
        self._current_action = action

        allowed, reason = self.risk_manager.can_execute(
            action,
            self.config.position_size,
            self.config.leverage
        )

        if allowed and action != "NO_ACTION":
            is_close = (action == "CLOSE_POSITION")
            order_intent = self.executor.prepare_order(
                action,
                size=self.config.position_size,
                is_close=is_close
            )
            # In phase 1, we log but don't actually submit to exchange
            self._log_order_intent(order_intent)
            self.risk_manager.record_last_action()
        else:
            self._log_no_action(action, reason)

    def _log_order_intent(self, intent: dict):
        print(f"[Strategy] Order intent: {intent}")

    def _log_no_action(self, action: str, reason: str):
        print(f"[Strategy] No action: {action}, reason: {reason}")
```

**Step 5: Run test to verify it passes**

Run: `pytest tests/strategy/test_chan_perp_strategy.py -v`
Expected: All tests pass (1 passed).

**Step 6: Commit**

```bash
git add src/hummingbot_chan/strategy/chan_perp_strategy.py src/hummingbot_chan/strategy/config.py tests/strategy/test_chan_perp_strategy.py
git commit -m "feat: create strategy entrypoint skeleton"
```

---

### Task 10: Integration Test: Full Decision Pipeline

**Files:**
- Create: `tests/integration/test_pipeline.py`

**Step 1: Write integration test covering signal -> decision -> risk -> execution**

`tests/integration/test_pipeline.py`:
```python
from hummingbot_chan.strategy.chan_perp_strategy import ChanPerpStrategy, StrategyConfig
from hummingbot_chan.signal_engine.stub import StubSignalProvider, Signal
from hummingbot_chan.state.store import StateStore
from hummingbot_chan.state.models import PositionState, PositionSide

def test_full_pipeline_open_long_from_flat():
    config = StrategyConfig(
        connector_name="binance_perpetual",
        symbol="BTC-USDT",
        leverage=3,
        position_size=1.0
    )
    strategy = ChanPerpStrategy(config=config)

    # Simulate starting flat
    strategy.state_store.save_position_state(PositionState(symbol="BTC-USDT", side=PositionSide.FLAT))

    # Override signal provider to emit LONG
    strategy.signal_provider = StubSignalProvider(symbol="BTC-USDT", fixed_signal=Signal.LONG)

    # Run one tick
    strategy.on_tick()

    # Verify action resolved to OPEN_LONG and risk allowed it
    assert strategy._current_action == "OPEN_LONG"

def test_full_pipeline_close_on_reverse_signal():
    config = StrategyConfig(
        connector_name="binance_perpetual",
        symbol="BTC-USDT",
        leverage=3,
        position_size=1.0
    )
    strategy = ChanPerpStrategy(config=config)

    # Simulate starting LONG
    strategy.state_store.save_position_state(PositionState(symbol="BTC-USDT", side=PositionSide.LONG, size=1.0))

    # Emit SHORT signal (reverse)
    strategy.signal_provider = StubSignalProvider(symbol="BTC-USDT", fixed_signal=Signal.SHORT)

    strategy.on_tick()

    assert strategy._current_action == "CLOSE_POSITION"
```

**Step 2: Run integration test**

Run: `pytest tests/integration/test_pipeline.py -v`
Expected: All tests pass (2 passed).

**Step 3: Commit**

```bash
mkdir -p tests/integration
touch tests/integration/__init__.py
git add tests/integration/test_pipeline.py
git commit -m "test: add integration tests for signal-decision-execution pipeline"
```

---

### Task 11: Add README and Usage Notes

**Files:**
- Create: `README.md`

**Step 1: Write README with project overview and development instructions**

`README.md`:
```markdown
# Hummingbot Chan Migration

Phase 1: Hummingbot-native perpetual futures strategy skeleton.

## Architecture

- Strategy entrypoint: `src/hummingbot_chan/strategy/chan_perp_strategy.py`
- Signal layer: `src/hummingbot_chan/signal_engine/` (stub for phase 1)
- Decision layer: `src/hummingbot_chan/decision/action_resolver.py`
- Execution layer: `src/hummingbot_chan/execution/`
- Risk layer: `src/hummingbot_chan/risk/risk_manager.py`
- State management: `src/hummingbot_chan/state/`

## Design Principles

- Phase 1 uses stub signal provider; real Chan logic will be integrated later.
- Reverse-signal policy: opposite signal closes position only; does not auto-flip.
- All state is explicit and testable.
- TDD workflow: each component has unit tests.

## Running Tests

```bash
pytest tests/ -v
```

## Next Steps

- Integrate with real Hummingbot connectors
- Replace stub with actual Chan signal adapter
- Add live trading guards and safety features
- Implement position tracking with exchange sync
```

**Step 2: Commit README**

```bash
git add README.md
git commit -m "docs: add project README"
```

---

### Task 12: Final Verification and Cleanup

**Step 1: Run full test suite**

Run: `pytest tests/ -v --tb=short`
Expected: All tests pass.

**Step 2: Verify repository structure matches design**

Check that all expected directories and files exist:
```bash
find src -type f -name "*.py" | sort
find tests -type f -name "*.py" | sort
```
Expected: Matches proposed module layout from design document.

**Step 3: Final commit for plan completion**

```bash
git add .
git commit -m "feat: complete phase 1 strategy skeleton with tests

- Signal interface with enums
- Stub signal provider
- State models and store
- Action resolver with reverse-signal close-only policy
- Risk manager with cooldown and position caps
- Execution adapter mapping actions to orders
- Strategy entrypoint with lifecycle orchestration
- Unit and integration tests
- README documentation"
```

---

## Implementation Complete

Upon completing these tasks, the repository will contain a fully tested Hummingbot-native strategy skeleton ready for phase 2 Chan logic integration.

---

**Plan saved to `docs/plans/2026-03-16-hummingbot-chan-perp-implementation.md`.**

**Two execution options:**

**1. Subagent-Driven (this session)** - I dispatch fresh subagent per task, review between tasks, fast iteration

**2. Parallel Session (separate)** - Open new session with executing-plans, batch execution with checkpoints

**Which approach?**