"""Did past signals work? Put this file in the bot folder (next to run.sh).

  python3 check_signals.py BTCUSDT 15m 180          SELL signals, last 180 days
  python3 check_signals.py BTCUSDT 1h 365 BUY
"""
import csv
import random
import sys
import time
from bisect import bisect_right
from datetime import datetime, timezone
from http.client import HTTPException

from signalbot.analysis import HIGHER
from signalbot.http import get_json
from signalbot.market import URL, Candle
from signalbot.strategy import STRATEGIES, run_strategy

FEE = 0.001      # 0.1% per side
MAX_HOLD = 96    # close the trade after this many candles
MS = {"5m": 300_000, "15m": 900_000, "1h": 3_600_000,
      "4h": 14_400_000, "1d": 86_400_000, "1w": 604_800_000}


def fetch(params, tries=6):
    """One request, repeated if the connection fails."""
    for attempt in range(1, tries + 1):
        try:
            return get_json(URL, params)
        except (OSError, HTTPException, ValueError) as error:
            if attempt == tries:
                raise
            wait = 5 * attempt
            print(f"  {type(error).__name__}, trying again in {wait}s...", flush=True)
            time.sleep(wait)


def download(pair, tf, count):
    rows, end = [], int(time.time() * 1000)
    while len(rows) < count:
        part = fetch({"symbol": pair, "interval": tf, "limit": 1000, "endTime": end})
        if not part:
            break
        rows = part + rows
        end = part[0][0] - 1
        time.sleep(0.2)
    now = time.time() * 1000
    return [Candle(float(r[2]), float(r[3]), float(r[4]), r[6], float(r[1]), float(r[5]))
            for r in rows if r[6] < now]


def trade(candles, i, side, atr):
    """Enter at the open after candle i. Return (result in R, outcome) or None."""
    d = 1 if side == "BUY" else -1
    stop = candles[i].close - d * 1.5 * atr
    target = candles[i].close + d * 3 * atr
    future = candles[i + 1:i + 1 + MAX_HOLD]
    if not future:
        return None
    entry = future[0].open
    if d * (entry - stop) <= 0 or d * (target - entry) <= 0:
        return None  # price already passed the stop or target
    exit_price, outcome = None, "expired"
    for c in future:
        if (c.low <= stop) if d == 1 else (c.high >= stop):  # stop counts first
            exit_price = min(stop, c.open) if d == 1 else max(stop, c.open)
            outcome = "stop"
            break
        if (c.high >= target) if d == 1 else (c.low <= target):
            exit_price, outcome = target, "target"
            break
    if exit_price is None:
        if len(future) < MAX_HOLD:
            return None  # still open
        exit_price = future[-1].close
    profit = d * (exit_price - entry) - FEE * (entry + exit_price)
    return profit / abs(entry - stop), outcome


def check(candles, higher, side, strategy="score"):
    higher_times = [c.close_time for c in higher]
    found, atrs, previous = [], [], None
    for i in range(999, len(candles)):
        now = candles[i].close_time
        end = bisect_right(higher_times, now)  # only candles closed by then
        r = run_strategy(strategy, candles[i - 999:i + 1], higher[max(0, end - 300):end])
        atrs.append((i, r.atr))
        if r.side == side and previous != side:  # a new signal, like an auto alert
            result = trade(candles, i, side, r.atr)
            if result:
                found.append((now, r.price, r.score, *result))
        previous = r.side
    return found, atrs


def random_average(candles, atrs, side, samples=5000):
    random.seed(1)
    results = [trade(candles, i, side, a) for i, a in random.choices(atrs, k=samples)]
    values = [x[0] for x in results if x]
    return sum(values) / len(values)


def main():
    pair = sys.argv[1] if len(sys.argv) > 1 else "BTCUSDT"
    tf = sys.argv[2] if len(sys.argv) > 2 else "15m"
    days = int(sys.argv[3]) if len(sys.argv) > 3 else 180
    side = sys.argv[4].upper() if len(sys.argv) > 4 else "SELL"
    strategy = sys.argv[5] if len(sys.argv) > 5 else "score"
    if strategy not in STRATEGIES:
        sys.exit("Strategies: " + ", ".join(STRATEGIES))
    high_tf = HIGHER[tf]
    print("Downloading candles...")
    candles = download(pair, tf, days * 86_400_000 // MS[tf] + 1000)
    higher = download(pair, high_tf, days * 86_400_000 // MS[high_tf] + 1300)
    print("Replaying the bot, this can take a few minutes...")
    found, atrs = check(candles, higher, side, strategy)
    if not found:
        print("No signals found.")
        return
    n = len(found)
    wins = sum(f[3] > 0 for f in found)
    average = sum(f[3] for f in found) / n
    print(f"\n{pair} {tf} {side} [{strategy}], last {days} days, after fees")
    print(f"Signals: {n}")
    for name in ("target", "stop", "expired"):
        print(f"  {name}: {sum(f[4] == name for f in found)}")
    print(f"Profitable: {100 * wins / n:.0f}%")
    print(f"Average per trade: {average:+.2f} R   (R = the amount risked)")
    print(f"Total: {average * n:+.1f} R")
    print(f"Random entries average: {random_average(candles, atrs, side):+.2f} R")
    name = f"signals_{pair}_{tf}_{side}_{strategy}.csv"
    with open(name, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time_utc", "price", "score", "result_R", "outcome"])
        for t, price, score, value, outcome in found:
            when = datetime.fromtimestamp((t + 1) / 1000, timezone.utc)
            w.writerow([f"{when:%Y-%m-%d %H:%M}", price, score, round(value, 2), outcome])
    print(f"Every signal is listed in {name}")


if __name__ == "__main__":
    main()

