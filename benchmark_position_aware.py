"""Benchmark: Position-aware strategy behavior analysis.

Run a sanity check on the position-aware strategy path with
realistic historical-style data to understand behavior patterns.
"""

import pandas as pd
from hummingbot_chan.hb_integration.native_bridge import NativeBridge


def generate_realistic_btc_data(
    n_bars: int = 2000, start_price: float = 45000
) -> pd.DataFrame:
    """Generate realistic BTC-like price data with trends and reversals."""
    import random

    random.seed(42)

    close = [start_price]
    high = [start_price * 1.01]
    low = [start_price * 0.99]
    volume = [50000]

    volatility = 0.015
    trend = 0

    for i in range(1, n_bars):
        if i % 200 == 0:
            trend = random.choice([-1, 0, 1])
            volatility = random.uniform(0.01, 0.025)

        change = random.gauss(trend * 0.002, volatility)
        new_price = close[-1] * (1 + change)

        if random.random() < 0.1:
            new_price = close[-1] * random.uniform(0.98, 1.02)

        close.append(new_price)
        high.append(new_price * random.uniform(1.001, 1.015))
        low.append(new_price * random.uniform(0.985, 0.999))
        volume.append(int(random.gauss(50000, 15000)))

    return pd.DataFrame(
        {
            "close": close,
            "high": high,
            "low": low,
            "volume": volume,
        }
    )


def run_benchmark():
    """Run benchmark and analyze behavior."""
    print("=" * 60)
    print("POSITION-AWARE STRATEGY BENCHMARK")
    print("=" * 60)

    n_bars = 2000
    df = generate_realistic_btc_data(n_bars=n_bars)

    print(f"\nData window: {n_bars} bars (roughly 83 days of 1h)")
    print(f"Price range: {df['close'].min():.2f} - {df['close'].max():.2f}")

    configs = [
        {"name": "Conservative", "min_bars": 100, "max_adds": 1},
        {"name": "Moderate", "min_bars": 50, "max_adds": 3},
        {"name": "Aggressive", "min_bars": 30, "max_adds": 5},
    ]

    for cfg in configs:
        print(f"\n{'=' * 60}")
        print(
            f"Config: {cfg['name']} (min_bars={cfg['min_bars']}, max_adds={cfg['max_adds']})"
        )
        print("=" * 60)

        bridge = NativeBridge(
            symbol="BTC-USDT",
            timeframe="1h",
            min_bars=cfg["min_bars"],
            max_adds=cfg["max_adds"],
        )

        result = bridge.run_native_backtest_position_aware(df)

        print(f"\n--- Summary ---")
        print(f"Bars processed: {result.bars_processed}")
        print(f"Signals generated: {result.signals_generated}")
        print(f"Action transitions: {result.action_transitions}")
        print(
            f"Signals/Action ratio: {result.signals_generated}/{result.action_transitions}"
        )

        print(f"\n--- Position State ---")
        print(f"Last effective side: {result.last_effective_side}")
        print(f"Final entry count: {result.entry_count}")

        action_counts = {}
        for t in result.transition_history:
            action = t["action"]
            action_counts[action] = action_counts.get(action, 0) + 1

        print(f"\n--- Action Distribution ---")
        for action, count in sorted(action_counts.items(), key=lambda x: -x[1]):
            pct = (
                count / len(result.transition_history) * 100
                if result.transition_history
                else 0
            )
            print(f"  {action}: {count} ({pct:.1f}%)")

        print(f"\n--- Sample Transitions (first 10) ---")
        for i, t in enumerate(result.transition_history[:10]):
            print(
                f"  {i + 1}. bar {t['bar_index']}: {t['action']} | side={t['effective_side']} | entries={t['entry_count']}"
            )

        print(f"\n--- Sample Transitions (last 10) ---")
        for i, t in enumerate(result.transition_history[-10:]):
            print(
                f"  {len(result.transition_history) - 9 + i}. bar {t['bar_index']}: {t['action']} | side={t['effective_side']} | entries={t['entry_count']}"
            )

        add_spam = sum(
            1
            for t in result.transition_history
            if t["action"] in ("ADD_LONG", "ADD_SHORT")
        )
        reversal_count = sum(
            1 for t in result.transition_history if "REVERSE" in t["action"]
        )

        print(f"\n--- Behavioral Observations ---")
        print(f"  Add events: {add_spam}")
        print(f"  Reversal events: {reversal_count}")
        print(
            f"  Add spam ratio: {add_spam / len(result.transition_history) * 100:.1f}%"
            if result.transition_history
            else "  N/A"
        )

    print("\n" + "=" * 60)
    print("BENCHMARK COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    run_benchmark()
