"""Test every strategy on five coins. Keep next to check_signals.py.

  python3 test_all.py
"""
import json
import os

from check_signals import MS, download, random_average, trade
from signalbot.analysis import HIGHER
from signalbot.strategy import STRATEGIES, run_strategy

COINS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]
TF, DAYS = "4h", 1460
SIDES = ["BUY", "SELL"]


def test_coin(coin):
    candles = download(coin, TF, DAYS * 86_400_000 // MS[TF] + 1000)
    higher = download(coin, HIGHER[TF], DAYS * 86_400_000 // MS[HIGHER[TF]] + 1300)
    times = [c.close_time for c in higher]
    middle = candles[(999 + len(candles)) // 2].close_time
    out, atrs = {}, []
    for number, name in enumerate(STRATEGIES, 1):
        print(f"  {coin}: {number}/{len(STRATEGIES)} {name}", flush=True)
        rows = {s: [] for s in SIDES}
        previous, end = None, 0
        for i in range(999, len(candles)):
            while end < len(times) and times[end] <= candles[i].close_time:
                end += 1
            r = run_strategy(name, candles[i - 999:i + 1], higher[max(0, end - 300):end])
            if number == 1:
                atrs.append((i, r.atr))
            if r.side and r.side != previous:  # a new signal
                result = trade(candles, i, r.side, r.atr)
                if result:  # [result in R, is it in the newer half?]
                    rows[r.side].append([result[0], candles[i].close_time > middle])
            previous = r.side
        for s in SIDES:
            out[f"{name} {s}"] = rows[s]
    for s in SIDES:
        out[f"random {s}"] = random_average(candles, atrs, s)
    return out


def mean(values):
    return sum(values) / len(values) if values else 0.0


def report(data):
    table = []
    for name in STRATEGIES:
        for s in SIDES:
            key = f"{name} {s}"
            rows = [row for coin in data.values() for row in coin[key]]
            if not rows:
                continue
            avg = mean([r for r, _ in rows])
            old = mean([r for r, new in rows if not new])
            new = mean([r for r, is_new in rows if is_new])
            good = sum(mean([r for r, _ in c[key]]) > 0 for c in data.values())
            rand = mean([c[f"random {s}"] for c in data.values()])
            passed = (len(rows) >= 100 and avg >= 0.10 and avg - rand >= 0.10
                      and good >= 4 and old > 0 and new > 0)
            table.append((avg, key, len(rows), rand, good, old, new, passed))
    print(f"\n{'strategy':24}{'trades':>7}{'avg R':>7}{'random':>7}{'coins':>6}{'older':>7}{'newer':>7}")
    for avg, key, n, rand, good, old, new, passed in sorted(table, reverse=True):
        print(f"{key:24}{n:7}{avg:+7.2f}{rand:+7.2f}{good:4}/{len(data)}{old:+7.2f}{new:+7.2f}"
              + ("  PASS" if passed else ""))


def main():
    data = {}
    for coin in COINS:
        saved = f"test_all_{coin}_{TF}.json"
        if os.path.exists(saved):  # finished earlier, don't repeat it
            with open(saved) as f:
                data[coin] = json.load(f)
            continue
        print(f"Testing {coin}...", flush=True)
        data[coin] = test_coin(coin)
        with open(saved, "w") as f:
            json.dump(data[coin], f)
    report(data)


if __name__ == "__main__":
    main()
