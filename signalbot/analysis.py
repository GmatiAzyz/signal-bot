from dataclasses import dataclass
from typing import Optional

from .indicators import atr, ema, rsi_series

HIGHER = {"5m": "1h", "15m": "1h", "1h": "4h", "4h": "1d", "1d": "1w"}
AHEAD = 12


@dataclass
class Report:
    price: float
    score: int
    side: Optional[str]
    trend: str
    higher: str
    rsi: float
    momentum: str
    volume: float
    support: Optional[float]
    resistance: Optional[float]
    atr: float
    history: Optional[tuple]  # (cases, percent higher)
    candle: int


def direction(closes):
    return 1 if ema(closes, 20)[-1] > ema(closes, 50)[-1] else -1


def histogram(closes):
    macd = [a - b for a, b in zip(ema(closes, 12), ema(closes, 26))]
    return [m - s for m, s in zip(macd, ema(macd, 9))]


def pivots(values, pick, width=5):
    return [(i, values[i]) for i in range(width, len(values) - width)
            if values[i] == pick(values[i - width:i + width + 1])]


def levels(candles, tolerance):
    """Prices where the market turned at least twice."""
    points = sorted(v for _, v in pivots([c.high for c in candles], max) +
                    pivots([c.low for c in candles], min))
    groups = []
    for p in points:
        if groups and p - groups[-1][0] <= tolerance:
            groups[-1].append(p)
        else:
            groups.append([p])
    return [sum(g) / len(g) for g in groups if len(g) >= 2]


def trendline(candles, up):
    """Least squares line through the last 3 swing lows (up) or highs (down)."""
    values = [c.low if up else c.high for c in candles]
    points = pivots(values, min if up else max)[-3:]
    if len(points) < 2:
        return None
    mx = sum(x for x, _ in points) / len(points)
    my = sum(y for _, y in points) / len(points)
    slope = sum((x - mx) * (y - my) for x, y in points) / sum((x - mx) ** 2 for x, _ in points)
    if (slope > 0) != up:
        return None
    return points[0][0], slope, my - slope * mx


def similar(closes):
    """Past candles with the same trend, momentum and RSI zone: how often price rose."""
    fast, slow, hist, strength = ema(closes, 20), ema(closes, 50), histogram(closes), rsi_series(closes)

    def shape(i):
        return fast[i] > slow[i], hist[i] > 0, int(strength[i] // 10)

    now, i, results = shape(len(closes) - 1), 60, []
    while i < len(closes) - AHEAD:
        if shape(i) == now:
            results.append(closes[i + AHEAD] > closes[i])
            i += AHEAD  # no overlapping cases
        else:
            i += 1
    if len(results) < 10:
        return None
    return len(results), round(100 * sum(results) / len(results))


def analyze(candles, higher_candles):
    if len(candles) < 200 or len(higher_candles) < 50:
        raise ValueError("not enough history")
    closes = [c.close for c in candles]
    price, strength = closes[-1], rsi_series(closes)[-1]
    trend, higher = direction(closes), direction([c.close for c in higher_candles])
    hist = histogram(closes)
    average = sum(c.volume for c in candles[-21:-1]) / 20
    volume = candles[-1].volume / average if average else 1.0

    score = 30 * trend + 20 * higher + (10 if price > ema(closes, 200)[-1] else -10)
    score += 15 if hist[-1] > 0 else -15
    score += 10 if strength > 55 else -10 if strength < 45 else 0
    score += -10 if strength > 70 else 10 if strength < 30 else 0
    if volume > 1.2:
        score += 15 if price >= candles[-1].open else -15
    score = max(-100, min(100, score))

    width = atr(candles)
    found = levels(candles[-200:], width * 0.5)
    return Report(
        price=price, score=score,
        side="BUY" if score >= 50 and strength < 70 else "SELL" if score <= -50 and strength > 30 else None,
        trend="up" if trend > 0 else "down", higher="up" if higher > 0 else "down",
        rsi=strength, momentum="rising" if hist[-1] > hist[-2] else "falling",
        volume=volume,
        support=max((l for l in found if l < price), default=None),
        resistance=min((l for l in found if l > price), default=None),
        atr=width, history=similar(closes), candle=candles[-1].close_time)
