"""
Strategy-aware chart generation.

draw(pair, timeframe, candles, result, strategy="score")
"""

import os
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .analysis import trendline
from .indicators import (
    ema, rsi_series, bollinger, supertrend, stochastic, macd, adx
)

SHOW = 120


def _candles(ax, view, x, colors):
    ax.vlines(x, [c.low for c in view], [c.high for c in view], colors=colors, linewidth=1)
    ax.bar(x, [abs(c.close - c.open) for c in view],
           bottom=[min(c.open, c.close) for c in view], color=colors, width=0.7)


def _volume(ax, view, x, colors):
    ax.bar(x, [c.volume for c in view], color=colors)
    ax.set_ylabel("Volume")


def _rsi(ax, closes):
    ax.plot(range(SHOW), rsi_series(closes)[-SHOW:], color="purple", linewidth=1.2)
    for level in (30, 70):
        ax.axhline(level, color="gray", linestyle=":", linewidth=0.8)
    ax.set_ylabel("RSI")
    ax.set_ylim(0, 100)


def draw(pair, timeframe, candles, result, strategy="score"):
    closes = [c.close for c in candles]
    view = candles[-SHOW:]
    x = range(len(view))
    colors = ["#26a69a" if c.close >= c.open else "#ef5350" for c in view]

    score = getattr(result, "score", 0) or 0
    side = getattr(result, "side", None)
    extras = getattr(result, "extras", {}) or {}
    trend = extras.get("trend") or getattr(result, "trend", "up")
    support = extras.get("support") or getattr(result, "support", None)
    resistance = extras.get("resistance") or getattr(result, "resistance", None)

    title = f"{pair} {timeframe}  [{strategy}]"
    if score:
        title += f"  score {score:+d}"
    if side:
        title += f"  → {side}"

    if strategy == "macd":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [3.5, 1, 1.5]})
        _candles(top, view, x, colors)
        for period, style in ((20, "-"), (50, "--")):
            top.plot(x, ema(closes, period)[-SHOW:], linewidth=1.1,
                     linestyle=style, label=f"EMA {period}")
        top.set_title(title)
        top.legend(loc="upper left", fontsize=8)
        _volume(vol, view, x, colors)

        macd_line, signal_line, hist = macd(closes)
        bottom.bar(x, hist[-SHOW:],
                   color=["#26a69a" if h >= 0 else "#ef5350" for h in hist[-SHOW:]], width=0.7)
        bottom.plot(x, macd_line[-SHOW:], color="#2196f3", linewidth=1.2, label="MACD")
        bottom.plot(x, signal_line[-SHOW:], color="#ff9800", linewidth=1.1, label="Signal")
        bottom.axhline(0, color="gray", linestyle=":", linewidth=0.8)
        bottom.legend(loc="upper left", fontsize=7)
        bottom.set_ylabel("MACD")

    elif strategy == "stoch_rsi":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [3.5, 1, 1.5]})
        _candles(top, view, x, colors)
        top.plot(x, ema(closes, 20)[-SHOW:], linewidth=1.1, label="EMA 20")
        top.set_title(title)
        top.legend(loc="upper left", fontsize=8)
        _volume(vol, view, x, colors)

        k, d = stochastic(candles)
        bottom.plot(x, k[-SHOW:], color="#2196f3", linewidth=1.2, label="%K")
        bottom.plot(x, d[-SHOW:], color="#ff9800", linewidth=1.1, label="%D")
        bottom.axhline(80, color="gray", linestyle=":", linewidth=0.8)
        bottom.axhline(20, color="gray", linestyle=":", linewidth=0.8)
        bottom.axhline(50, color="gray", linestyle="--", linewidth=0.6)
        bottom.set_ylim(0, 100)
        bottom.legend(loc="upper left", fontsize=7)
        bottom.set_ylabel("Stoch")

    elif strategy == "bollinger":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [4, 1, 1]})
        _candles(top, view, x, colors)
        mid, upper, lower = bollinger(closes, 20, 2.0)
        top.plot(x, mid[-SHOW:], color="#2196f3", linewidth=1.1, label="BB Mid")
        top.plot(x, upper[-SHOW:], color="#ef5350", linewidth=1.0, linestyle="--", label="BB Upper")
        top.plot(x, lower[-SHOW:], color="#26a69a", linewidth=1.0, linestyle="--", label="BB Lower")
        top.fill_between(x, lower[-SHOW:], upper[-SHOW:], color="#90caf9", alpha=0.15)
        top.set_title(title)
        top.legend(loc="upper left", fontsize=8)
        _volume(vol, view, x, colors)
        _rsi(bottom, closes)

    elif strategy == "supertrend":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [4, 1, 1]})
        _candles(top, view, x, colors)
        st, direction = supertrend(candles, period=10, mult=3.0)
        st_view, dir_view = st[-SHOW:], direction[-SHOW:]
        for i in range(1, len(st_view)):
            if st_view[i] is None or st_view[i - 1] is None:
                continue
            color = "#26a69a" if dir_view[i] == 1 else "#ef5350"
            top.plot([i - 1, i], [st_view[i - 1], st_view[i]], color=color, linewidth=1.8)
        top.plot([], [], color="#26a69a", linewidth=1.8, label="ST Up")
        top.plot([], [], color="#ef5350", linewidth=1.8, label="ST Down")
        top.set_title(title)
        top.legend(loc="upper left", fontsize=8)
        _volume(vol, view, x, colors)

        adx_s, _, _ = adx(candles)
        bottom.plot(x, [v if v is not None else 0 for v in adx_s[-SHOW:]],
                    color="#9c27b0", linewidth=1.2, label="ADX")
        bottom.axhline(20, color="gray", linestyle=":", linewidth=0.8)
        bottom.axhline(25, color="orange", linestyle=":", linewidth=0.8)
        bottom.legend(loc="upper left", fontsize=7)
        bottom.set_ylabel("ADX")

    elif strategy == "ema_cross":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [4, 1, 1]})
        _candles(top, view, x, colors)
        ema20 = ema(closes, 20)[-SHOW:]
        ema50 = ema(closes, 50)[-SHOW:]
        top.plot(x, ema20, color="#2196f3", linewidth=1.4, label="EMA 20")
        top.plot(x, ema50, color="#ff9800", linewidth=1.4, label="EMA 50")
        top.fill_between(x, ema20, ema50, where=[a > b for a, b in zip(ema20, ema50)],
                         color="#26a69a", alpha=0.1)
        top.fill_between(x, ema20, ema50, where=[a <= b for a, b in zip(ema20, ema50)],
                         color="#ef5350", alpha=0.1)
        top.set_title(title)
        top.legend(loc="upper left", fontsize=8)
        _volume(vol, view, x, colors)
        _rsi(bottom, closes)

    else:
        # score (default)
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [4, 1, 1]})
        _candles(top, view, x, colors)
        for period in (20, 50):
            top.plot(x, ema(closes, period)[-SHOW:], linewidth=1.2, label=f"EMA {period}")
        for value, name, color in ((support, "Support", "green"),
                                   (resistance, "Resistance", "red")):
            if value:
                top.axhline(value, color=color, linestyle="--", linewidth=1,
                            label=f"{name} {value:.6g}")
        line = trendline(view, trend == "up")
        if line:
            start, slope, base = line
            top.plot([start, len(view) - 1],
                     [base + slope * start, base + slope * (len(view) - 1)],
                     color="black", linewidth=1.3, label="Trend line")
        top.set_title(title)
        top.legend(loc="upper left", fontsize=8)
        _volume(vol, view, x, colors)
        _rsi(bottom, closes)

    figure.tight_layout()
    path = os.path.join(tempfile.gettempdir(), f"signalbot_{pair}.png")
    figure.savefig(path, dpi=100)
    plt.close(figure)
    return path
