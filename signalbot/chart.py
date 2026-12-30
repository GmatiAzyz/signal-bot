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
    ema, rsi_series, bollinger, supertrend, stochastic, macd, adx,
    ichimoku, vwap, obv, stochastic_rsi, cci, mfi, donchian,
    williams_r, roc, chaikin_money_flow, sma
)

SHOW = 120
SL_ATR = 1.5   # stop loss distance in ATR
TP_ATR = 3.0   # take profit distance in ATR


def _candles(ax, view, x, colors):
    ax.vlines(x, [c.low for c in view], [c.high for c in view],
              colors=colors, linewidth=1)
    ax.bar(x, [abs(c.close - c.open) for c in view],
           bottom=[min(c.open, c.close) for c in view],
           color=colors, width=0.7)


def _volume(ax, view, x, colors):
    ax.bar(x, [c.volume for c in view], color=colors)
    ax.set_ylabel("Volume")


def _rsi(ax, closes):
    values = rsi_series(closes)[-SHOW:]
    ax.plot(range(len(values)), values, color="purple", linewidth=1.2)
    for level in (30, 70):
        ax.axhline(level, color="gray", linestyle=":", linewidth=0.8)
    ax.set_ylabel("RSI")
    ax.set_ylim(0, 100)


def _average_range(candles, period=14):
    ranges = [
        max(c.high - c.low, abs(c.high - p.close), abs(c.low - p.close))
        for p, c in zip(candles[-period - 1:], candles[-period:])
    ]
    return sum(ranges) / len(ranges)


def _trade(ax, candles, result, side, length):
    """Draw the signal arrow, entry, stop loss and take profit."""
    if side not in ("BUY", "SELL"):
        return

    d = 1 if side == "BUY" else -1
    price = getattr(result, "price", None) or candles[-1].close
    width = getattr(result, "atr", None) or _average_range(candles)
    last = length - 1

    ax.scatter(last, price, marker="^" if d == 1 else "v", s=160,
               color="green" if d == 1 else "red", zorder=5)

    for name, value, color in (
        ("Entry", price, "blue"),
        ("SL", price - d * SL_ATR * width, "red"),
        ("TP", price + d * TP_ATR * width, "green")
    ):
        ax.hlines(value, last - 20, last + 8,
                  colors=color, linewidth=2, zorder=4)
        ax.text(last + 9, value, f"{name} {value:.6g}",
                color=color, va="center", fontsize=8)

    ax.set_xlim(-1, last + 28)


def _values(series):
    """Convert missing indicator values to NaN for Matplotlib."""
    return [float("nan") if v is None else v for v in series]


def _volume_average(candles, period=20):
    """Simple moving average of candle volume."""
    return sma([c.volume for c in candles], period)


def draw(pair, timeframe, candles, result, strategy="score"):
    closes = [c.close for c in candles]
    view = candles[-SHOW:]
    x = range(len(view))
    colors = [
        "#26a69a" if c.close >= c.open else "#ef5350"
        for c in view
    ]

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

    # ─────────────────────────────────────────────
    # MACD
    # ─────────────────────────────────────────────

    if strategy == "macd":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [3.5, 1, 1.5]}
        )

        _candles(top, view, x, colors)

        for period, style in ((20, "-"), (50, "--")):
            top.plot(
                x, ema(closes, period)[-SHOW:],
                linewidth=1.1, linestyle=style,
                label=f"EMA {period}"
            )

        top.set_title(title)
        top.legend(loc="upper left", fontsize=8)
        _volume(vol, view, x, colors)

        macd_line, signal_line, hist = macd(closes)

        bottom.bar(
            x, hist[-SHOW:],
            color=[
                "#26a69a" if h >= 0 else "#ef5350"
                for h in hist[-SHOW:]
            ],
            width=0.7
        )

        bottom.plot(
            x, macd_line[-SHOW:],
            color="#2196f3", linewidth=1.2, label="MACD"
        )

        bottom.plot(
            x, signal_line[-SHOW:],
            color="#ff9800", linewidth=1.1, label="Signal"
        )

        bottom.axhline(0, color="gray", linestyle=":", linewidth=0.8)
        bottom.legend(loc="upper left", fontsize=7)
        bottom.set_ylabel("MACD")

    # ─────────────────────────────────────────────
    # STOCHASTIC
    # ─────────────────────────────────────────────

    elif strategy == "stoch_rsi":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [3.5, 1, 1.5]}
        )

        _candles(top, view, x, colors)

        top.plot(
            x, ema(closes, 20)[-SHOW:],
            linewidth=1.1, label="EMA 20"
        )

        top.set_title(title)
        top.legend(loc="upper left", fontsize=8)
        _volume(vol, view, x, colors)

        k, d = stochastic(candles)

        bottom.plot(
            x, _values(k[-SHOW:]),
            color="#2196f3", linewidth=1.2, label="%K"
        )

        bottom.plot(
            x, _values(d[-SHOW:]),
            color="#ff9800", linewidth=1.1, label="%D"
        )

        bottom.axhline(80, color="gray", linestyle=":", linewidth=0.8)
        bottom.axhline(20, color="gray", linestyle=":", linewidth=0.8)
        bottom.axhline(50, color="gray", linestyle="--", linewidth=0.6)
        bottom.set_ylim(0, 100)
        bottom.legend(loc="upper left", fontsize=7)
        bottom.set_ylabel("Stoch")

    # ─────────────────────────────────────────────
    # BOLLINGER BANDS
    # ─────────────────────────────────────────────

    elif strategy == "bollinger":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [4, 1, 1]}
        )

        _candles(top, view, x, colors)

        mid, upper, lower = bollinger(closes, 20, 2.0)

        top.plot(
            x, _values(mid[-SHOW:]),
            color="#2196f3", linewidth=1.1, label="BB Mid"
        )

        top.plot(
            x, _values(upper[-SHOW:]),
            color="#ef5350", linewidth=1.0,
            linestyle="--", label="BB Upper"
        )

        top.plot(
            x, _values(lower[-SHOW:]),
            color="#26a69a", linewidth=1.0,
            linestyle="--", label="BB Lower"
        )

        top.fill_between(
            x, _values(lower[-SHOW:]), _values(upper[-SHOW:]),
            color="#90caf9", alpha=0.15
        )

        top.set_title(title)
        top.legend(loc="upper left", fontsize=8)
        _volume(vol, view, x, colors)
        _rsi(bottom, closes)

    # ─────────────────────────────────────────────
    # SUPERTREND
    # ─────────────────────────────────────────────

    elif strategy == "supertrend":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [4, 1, 1]}
        )

        _candles(top, view, x, colors)

        st, direction = supertrend(candles, period=10, mult=3.0)
        st_view, dir_view = st[-SHOW:], direction[-SHOW:]

        for i in range(1, len(st_view)):
            if st_view[i] is None or st_view[i - 1] is None:
                continue

            color = "#26a69a" if dir_view[i] == 1 else "#ef5350"

            top.plot(
                [i - 1, i],
                [st_view[i - 1], st_view[i]],
                color=color, linewidth=1.8
            )

        top.plot([], [], color="#26a69a", linewidth=1.8, label="ST Up")
        top.plot([], [], color="#ef5350", linewidth=1.8, label="ST Down")

        top.set_title(title)
        top.legend(loc="upper left", fontsize=8)
        _volume(vol, view, x, colors)

        adx_s, _, _ = adx(candles)

        bottom.plot(
            x, _values(adx_s[-SHOW:]),
            color="#9c27b0", linewidth=1.2, label="ADX"
        )

        bottom.axhline(20, color="gray", linestyle=":", linewidth=0.8)
        bottom.axhline(25, color="orange", linestyle=":", linewidth=0.8)
        bottom.legend(loc="upper left", fontsize=7)
        bottom.set_ylabel("ADX")

    # ─────────────────────────────────────────────
    # EMA CROSS
    # ─────────────────────────────────────────────

    elif strategy == "ema_cross":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [4, 1, 1]}
        )

        _candles(top, view, x, colors)

        ema20 = ema(closes, 20)[-SHOW:]
        ema50 = ema(closes, 50)[-SHOW:]

        top.plot(
            x, ema20, color="#2196f3",
            linewidth=1.4, label="EMA 20"
        )

        top.plot(
            x, ema50, color="#ff9800",
            linewidth=1.4, label="EMA 50"
        )

        top.fill_between(
            x, ema20, ema50,
            where=[a > b for a, b in zip(ema20, ema50)],
            color="#26a69a", alpha=0.1
        )

        top.fill_between(
            x, ema20, ema50,
            where=[a <= b for a, b in zip(ema20, ema50)],
            color="#ef5350", alpha=0.1
        )

        top.set_title(title)
        top.legend(loc="upper left", fontsize=8)
        _volume(vol, view, x, colors)
        _rsi(bottom, closes)

    # ─────────────────────────────────────────────
    # ICHIMOKU
    # ─────────────────────────────────────────────

    elif strategy == "ichimoku":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(11, 9),
            gridspec_kw={"height_ratios": [4, 1, 1]}
        )

        _candles(top, view, x, colors)

        tenkan, kijun, span_a, span_b, chikou = ichimoku(candles)

        tenkan = tenkan[-SHOW:]
        kijun = kijun[-SHOW:]
        span_a = span_a[-SHOW:]
        span_b = span_b[-SHOW:]
        chikou = chikou[-SHOW:]

        top.plot(
            x, _values(tenkan),
            color="#2196f3", linewidth=1.1, label="Tenkan"
        )

        top.plot(
            x, _values(kijun),
            color="#ef5350", linewidth=1.1, label="Kijun"
        )

        top.plot(
            x, _values(span_a),
            color="#26a69a", linewidth=1.0, label="Senkou A"
        )

        top.plot(
            x, _values(span_b),
            color="#ff9800", linewidth=1.0, label="Senkou B"
        )

        top.fill_between(
            x, _values(span_a), _values(span_b),
            where=[
                a is not None and b is not None and a >= b
                for a, b in zip(span_a, span_b)
            ],
            color="#26a69a", alpha=0.18
        )

        top.fill_between(
            x, _values(span_a), _values(span_b),
            where=[
                a is not None and b is not None and a < b
                for a, b in zip(span_a, span_b)
            ],
            color="#ef5350", alpha=0.18
        )

        # Chikou is plotted 26 candles backwards,
        # following the traditional Ichimoku chart convention.
        chikou_x = [i - 26 for i in x]

        top.plot(
            chikou_x, _values(chikou),
            color="#9c27b0", linewidth=1.0,
            alpha=0.8, label="Chikou"
        )

        top.set_title(title)
        top.legend(loc="upper left", fontsize=7)
        _volume(vol, view, x, colors)
        _rsi(bottom, closes)

    # ─────────────────────────────────────────────
    # VWAP REVERSION
    # ─────────────────────────────────────────────

    elif strategy == "vwap_reversion":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [4, 1, 1]}
        )

        _candles(top, view, x, colors)

        vw = vwap(candles, period=20)[-SHOW:]

        top.plot(
            x, _values(vw),
            color="#ff9800", linewidth=1.6, label="VWAP 20"
        )

        top.set_title(title)
        top.legend(loc="upper left", fontsize=8)
        _volume(vol, view, x, colors)
        _rsi(bottom, closes)

    # ─────────────────────────────────────────────
    # DONCHIAN BREAKOUT
    # ─────────────────────────────────────────────

    elif strategy == "donchian_breakout":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [4, 1, 1]}
        )

        _candles(top, view, x, colors)

        upper, middle, lower = donchian(candles, period=20)

        upper = upper[-SHOW:]
        middle = middle[-SHOW:]
        lower = lower[-SHOW:]

        top.plot(
            x, _values(upper),
            color="#ef5350", linewidth=1.2, label="Upper Channel"
        )

        top.plot(
            x, _values(middle),
            color="#2196f3", linewidth=1.0, label="Middle"
        )

        top.plot(
            x, _values(lower),
            color="#26a69a", linewidth=1.2, label="Lower Channel"
        )

        top.fill_between(
            x, _values(lower), _values(upper),
            color="#90caf9", alpha=0.12
        )

        top.set_title(title)
        top.legend(loc="upper left", fontsize=8)
        _volume(vol, view, x, colors)
        _rsi(bottom, closes)

    # ─────────────────────────────────────────────
    # ADX TREND
    # ─────────────────────────────────────────────

    elif strategy == "adx_trend":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [4, 1, 1.5]}
        )

        _candles(top, view, x, colors)

        top.plot(
            x, ema(closes, 20)[-SHOW:],
            color="#2196f3", linewidth=1.1, label="EMA 20"
        )

        top.set_title(title)
        top.legend(loc="upper left", fontsize=8)
        _volume(vol, view, x, colors)

        adx_s, plus_di, minus_di = adx(candles)

        bottom.plot(
            x, _values(adx_s[-SHOW:]),
            color="#9c27b0", linewidth=1.4, label="ADX"
        )

        bottom.plot(
            x, _values(plus_di[-SHOW:]),
            color="#26a69a", linewidth=1.1, label="+DI"
        )

        bottom.plot(
            x, _values(minus_di[-SHOW:]),
            color="#ef5350", linewidth=1.1, label="-DI"
        )

        bottom.axhline(20, color="gray", linestyle=":", linewidth=0.8)
        bottom.axhline(25, color="orange", linestyle=":", linewidth=0.8)
        bottom.set_ylabel("ADX / DI")
        bottom.legend(loc="upper left", fontsize=7)

    # ─────────────────────────────────────────────
    # VOLUME BREAKOUT
    # ─────────────────────────────────────────────

    elif strategy == "volume_breakout":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [4, 1.5, 1]}
        )

        _candles(top, view, x, colors)

        top.plot(
            x, ema(closes, 20)[-SHOW:],
            color="#2196f3", linewidth=1.1, label="EMA 20"
        )

        top.set_title(title)
        top.legend(loc="upper left", fontsize=8)

        volumes = [c.volume for c in candles]
        average = _volume_average(candles, 20)

        vol_colors = [
            "#26a69a" if c.close >= c.open else "#ef5350"
            for c in view
        ]

        vol.bar(x, volumes[-SHOW:], color=vol_colors, label="Volume")
        vol.plot(
            x, _values(average[-SHOW:]),
            color="#ff9800", linewidth=1.2, label="Volume SMA 20"
        )

        vol.set_ylabel("Volume")
        vol.legend(loc="upper left", fontsize=7)
        _rsi(bottom, closes)

    # ─────────────────────────────────────────────
    # RSI DIVERGENCE
    # ─────────────────────────────────────────────

    elif strategy == "rsi_divergence":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [4, 1, 1.5]}
        )

        _candles(top, view, x, colors)

        top.plot(
            x, ema(closes, 20)[-SHOW:],
            color="#2196f3", linewidth=1.1, label="EMA 20"
        )

        top.set_title(title)
        top.legend(loc="upper left", fontsize=8)
        _volume(vol, view, x, colors)

        values = rsi_series(closes)[-SHOW:]

        bottom.plot(
            x, values,
            color="#9c27b0", linewidth=1.3, label="RSI 14"
        )

        bottom.axhline(70, color="#ef5350", linestyle=":", linewidth=0.9)
        bottom.axhline(30, color="#26a69a", linestyle=":", linewidth=0.9)
        bottom.axhline(50, color="gray", linestyle="--", linewidth=0.6)

        bottom.set_ylim(0, 100)
        bottom.set_ylabel("RSI")
        bottom.legend(loc="upper left", fontsize=7)

    # ─────────────────────────────────────────────
    # CCI REVERSAL
    # ─────────────────────────────────────────────

    elif strategy == "cci_reversal":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [4, 1, 1.5]}
        )

        _candles(top, view, x, colors)

        top.set_title(title)
        _volume(vol, view, x, colors)

        values = cci(candles, period=20)[-SHOW:]

        bottom.plot(
            x, _values(values),
            color="#2196f3", linewidth=1.3, label="CCI 20"
        )

        bottom.axhline(100, color="#ef5350", linestyle=":", linewidth=0.9)
        bottom.axhline(-100, color="#26a69a", linestyle=":", linewidth=0.9)
        bottom.axhline(0, color="gray", linestyle="--", linewidth=0.6)

        bottom.set_ylabel("CCI")
        bottom.legend(loc="upper left", fontsize=7)

    # ─────────────────────────────────────────────
    # MFI FLOW
    # ─────────────────────────────────────────────

    elif strategy == "mfi_flow":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [4, 1, 1.5]}
        )

        _candles(top, view, x, colors)

        top.set_title(title)
        _volume(vol, view, x, colors)

        values = mfi(candles, period=14)[-SHOW:]

        bottom.plot(
            x, _values(values),
            color="#2196f3", linewidth=1.3, label="MFI 14"
        )

        bottom.axhline(80, color="#ef5350", linestyle=":", linewidth=0.9)
        bottom.axhline(20, color="#26a69a", linestyle=":", linewidth=0.9)
        bottom.axhline(50, color="gray", linestyle="--", linewidth=0.6)

        bottom.set_ylim(0, 100)
        bottom.set_ylabel("MFI")
        bottom.legend(loc="upper left", fontsize=7)

    # ─────────────────────────────────────────────
    # WILLIAMS %R REVERSAL
    # ─────────────────────────────────────────────

    elif strategy == "williams_reversal":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [4, 1, 1.5]}
        )

        _candles(top, view, x, colors)

        top.set_title(title)
        _volume(vol, view, x, colors)

        values = williams_r(candles, period=14)[-SHOW:]

        bottom.plot(
            x, _values(values),
            color="#9c27b0", linewidth=1.3, label="Williams %R"
        )

        bottom.axhline(-20, color="#ef5350", linestyle=":", linewidth=0.9)
        bottom.axhline(-80, color="#26a69a", linestyle=":", linewidth=0.9)
        bottom.axhline(-50, color="gray", linestyle="--", linewidth=0.6)

        bottom.set_ylim(-100, 0)
        bottom.set_ylabel("Williams %R")
        bottom.legend(loc="upper left", fontsize=7)

    # ─────────────────────────────────────────────
    # ROC MOMENTUM
    # ─────────────────────────────────────────────

    elif strategy == "roc_momentum":
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [4, 1, 1.5]}
        )

        _candles(top, view, x, colors)

        top.set_title(title)
        _volume(vol, view, x, colors)

        values = roc(closes, period=12)[-SHOW:]

        bottom.plot(
            x, _values(values),
            color="#2196f3", linewidth=1.3, label="ROC 12"
        )

        bottom.axhline(0, color="gray", linestyle="--", linewidth=0.8)
        bottom.set_ylabel("ROC %")
        bottom.legend(loc="upper left", fontsize=7)

    # ─────────────────────────────────────────────
    # GENERAL STRATEGY CHART
    # ─────────────────────────────────────────────

    else:
        # Existing score chart and fallback visualization.
        figure, (top, vol, bottom) = plt.subplots(
            3, 1, sharex=True, figsize=(10, 8),
            gridspec_kw={"height_ratios": [4, 1, 1]}
        )

        _candles(top, view, x, colors)

        for period in (20, 50):
            top.plot(
                x, ema(closes, period)[-SHOW:],
                linewidth=1.2, label=f"EMA {period}"
            )

        for value, name, color in (
            (support, "Support", "green"),
            (resistance, "Resistance", "red")
        ):
            if value:
                top.axhline(
                    value, color=color, linestyle="--", linewidth=1,
                    label=f"{name} {value:.6g}"
                )

        line = trendline(view, trend == "up")

        if line:
            start, slope, base = line

            top.plot(
                [start, len(view) - 1],
                [
                    base + slope * start,
                    base + slope * (len(view) - 1)
                ],
                color="black", linewidth=1.3, label="Trend line"
            )

        top.set_title(title)
        top.legend(loc="upper left", fontsize=8)
        _volume(vol, view, x, colors)
        _rsi(bottom, closes)

    # Keep existing signal, entry, SL and TP annotations.
    _trade(top, candles, result, side, len(view))

    figure.tight_layout()

    path = os.path.join(
        tempfile.gettempdir(),
        f"signalbot_{pair}.png"
    )

    figure.savefig(path, dpi=100)
    plt.close(figure)

    return path
