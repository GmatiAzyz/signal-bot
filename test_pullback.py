"""Test a SELL pullback entry. Keep next to check_signals.py.

  python3 test_pullback.py BTCUSDT           build period: 2024-2025
  python3 test_pullback.py BTCUSDT final     final check: 2026
"""
import csv
import random
import sys
import time
from bisect import bisect_right
from datetime import datetime, timezone

from check_signals import FEE, MAX_HOLD, MS, download
from signalbot.indicators import atr_series, ema

RR = 2            # target = RR x risk
LOOKBACK = 3      # candles in which price must have touched EMA20
BUFFER = 0.25     # stop this many ATR above the pullback high


def ms(year):
    return datetime(year, 1, 1, tzinfo=timezone.utc).timestamp() * 1000


def trade(candles, i, stop):
    """Sell at the open after candle i. Return (result in R, outcome, exit index)."""
    future = candles[i + 1:i + 1 + MAX_HOLD]
    if not future or future[0].open >= stop:
        return None
    entry = future[0].open
    risk = stop - entry
    target = entry - RR * risk
    for j, c in enumerate(future):
        if c.high >= stop:  # stop counts first
            price, outcome = max(stop, c.open), "stop"
            break
        if c.low <= target:
            price, outcome = target, "target"
            break
    else:
        if len(future) < MAX_HOLD:
            return None
        price, outcome = future[-1].close, "expired"
    return (entry - price - FEE * (entry + price)) / risk, outcome, i + 1 + j


def check(candles, higher, start, end):
    closes = [c.close for c in candles]
    line = ema(closes, 20)
    atr = atr_series(candles)
    h_closes = [c.close for c in higher]
    fast, slow = ema(h_closes, 20), ema(h_closes, 50)
    h_times = [c.close_time for c in higher]
    found, allowed, distances, free_at = [], [], [], 0
    for i in range(200, len(candles)):
        c = candles[i]
        if not start <= c.close_time < end:
            continue
        h = bisect_right(h_times, c.close_time) - 1  # last closed 4h candle
        if h < 200 or fast[h] >= slow[h]:
            continue  # 4h trend must be down
        allowed.append(i)
        recent = range(i - LOOKBACK + 1, i + 1)
        touched = any(candles[k].high >= line[k] for k in recent)
        if i < free_at or not (touched and c.close < line[i] and c.close < c.open):
            continue
        stop = max(candles[k].high for k in recent) + BUFFER * atr[i]
        result = trade(candles, i, stop)
        if result:
            found.append((c.close_time, c.close, stop, *result[:2]))
            distances.append((stop - c.close) / atr[i])
            free_at = result[2]  # one open trade at a time
    return found, allowed, distances, atr


def random_average(candles, allowed, distances, atr, samples=5000):
    """Random sells in the same downtrends with the same stop sizes."""
    random.seed(1)
    values = []
    for _ in range(samples):
        i = random.choice(allowed)
        result = trade(candles, i, candles[i].close + random.choice(distances) * atr[i])
        if result:
            values.append(result[0])
    return sum(values) / len(values)


def main():
    pair = sys.argv[1] if len(sys.argv) > 1 else "BTCUSDT"
    final = sys.argv[2:] == ["final"]
    start, end = (ms(2026), ms(2027)) if final else (ms(2024), ms(2026))
    age = time.time() * 1000 - start
    print("Downloading candles...")
    candles = download(pair, "1h", int(age / MS["1h"]) + 1000)
    higher = download(pair, "4h", int(age / MS["4h"]) + 1000)
    found, allowed, distances, atr = check(candles, higher, start, end)
    if not found:
        print("No trades found.")
        return
    n = len(found)
    average = sum(f[3] for f in found) / n
    print(f"\n{pair} pullback SELL, {'2026' if final else '2024-2025'}, after fees")
    print(f"Trades: {n}")
    for name in ("target", "stop", "expired"):
        print(f"  {name}: {sum(f[4] == name for f in found)}")
    print(f"Profitable: {100 * sum(f[3] > 0 for f in found) / n:.0f}%")
    print(f"Average per trade: {average:+.2f} R")
    print(f"Total: {average * n:+.1f} R")
    print(f"Random entries average: {random_average(candles, allowed, distances, atr):+.2f} R")
    name = f"pullback_{pair}_{'2026' if final else 'build'}.csv"
    with open(name, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time_utc", "price", "stop", "result_R", "outcome"])
        for t, price, stop, value, outcome in found:
            when = datetime.fromtimestamp((t + 1) / 1000, timezone.utc)
            w.writerow([f"{when:%Y-%m-%d %H:%M}", price, round(stop, 2), round(value, 2), outcome])
    print(f"Saved to {name}")


if __name__ == "__main__":
    main()

