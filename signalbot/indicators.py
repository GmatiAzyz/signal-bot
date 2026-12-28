"""Pure-Python technical indicators. No external dependencies."""


def ema(values, period):
    if not values:
        return []
    out, k = [values[0]], 2 / (period + 1)
    for value in values[1:]:
        out.append(value * k + out[-1] * (1 - k))
    return out


def sma(values, period):
    if len(values) < period:
        return [None] * len(values)
    out = [None] * (period - 1)
    window = sum(values[:period])
    out.append(window / period)
    for i in range(period, len(values)):
        window += values[i] - values[i - period]
        out.append(window / period)
    return out


def wilder(values, period):
    """Return a single Wilder-smoothed value (last)."""
    if len(values) < period:
        return sum(values) / len(values) if values else 0.0
    avg = sum(values[:period]) / period
    for value in values[period:]:
        avg = (avg * (period - 1) + value) / period
    return avg


def wilder_series(values, period):
    """Return full Wilder-smoothed series (RMA)."""
    if len(values) < period:
        return [None] * len(values)
    out = [None] * (period - 1)
    avg = sum(values[:period]) / period
    out.append(avg)
    for value in values[period:]:
        avg = (avg * (period - 1) + value) / period
        out.append(avg)
    return out


def rsi(closes, period=14):
    diffs = [b - a for a, b in zip(closes, closes[1:])]
    gain = wilder([max(d, 0) for d in diffs], period)
    loss = wilder([max(-d, 0) for d in diffs], period)
    return 100 * gain / (gain + loss) if gain + loss else 50.0


def rsi_series(closes, period=14):
    diffs = [b - a for a, b in zip(closes, closes[1:])]
    if len(diffs) < period:
        return [50.0] * len(closes)
    gain = sum(max(d, 0) for d in diffs[:period]) / period
    loss = sum(max(-d, 0) for d in diffs[:period]) / period
    out = [50.0] * period
    for d in [0] + diffs[period:]:
        if len(out) > period:
            gain = (gain * (period - 1) + max(d, 0)) / period
            loss = (loss * (period - 1) + max(-d, 0)) / period
        out.append(100 * gain / (gain + loss) if gain + loss else 50.0)
    return out


def atr(candles, period=14):
    """Single ATR value (last)."""
    ranges = [max(c.high - c.low, abs(c.high - p.close), abs(c.low - p.close))
              for p, c in zip(candles, candles[1:])]
    return wilder(ranges, period)


def atr_series(candles, period=14):
    ranges = [max(c.high - c.low, abs(c.high - p.close), abs(c.low - p.close))
              for p, c in zip(candles, candles[1:])]
    series = wilder_series(ranges, period)
    return [None] + series  # align length with candles


def bollinger(closes, period=20, mult=2.0):
    """Return (middle, upper, lower) series. None until enough data."""
    mid = sma(closes, period)
    upper, lower = [], []
    for i, m in enumerate(mid):
        if m is None:
            upper.append(None)
            lower.append(None)
            continue
        window = closes[i - period + 1:i + 1]
        variance = sum((x - m) ** 2 for x in window) / period
        std = variance ** 0.5
        upper.append(m + mult * std)
        lower.append(m - mult * std)
    return mid, upper, lower


def stochastic(candles, k_period=14, d_period=3):
    """Return (%K, %D) series."""
    k_values = []
    for i in range(len(candles)):
        if i < k_period - 1:
            k_values.append(None)
            continue
        window = candles[i - k_period + 1:i + 1]
        highest = max(c.high for c in window)
        lowest = min(c.low for c in window)
        if highest == lowest:
            k_values.append(50.0)
        else:
            k_values.append(100 * (candles[i].close - lowest) / (highest - lowest))
    d_values = sma([v if v is not None else 50.0 for v in k_values], d_period)
    d_values = [None if k is None else d for k, d in zip(k_values, d_values)]
    return k_values, d_values


def macd(closes, fast=12, slow=26, signal=9):
    """Return (macd_line, signal_line, histogram) series."""
    fast_ema = ema(closes, fast)
    slow_ema = ema(closes, slow)
    macd_line = [a - b for a, b in zip(fast_ema, slow_ema)]
    signal_line = ema(macd_line, signal)
    hist = [m - s for m, s in zip(macd_line, signal_line)]
    return macd_line, signal_line, hist


def adx(candles, period=14):
    """Return (adx, +DI, -DI) series. ADX measures trend strength."""
    n = len(candles)
    if n < period + 1:
        return [None] * n, [None] * n, [None] * n

    plus_dm, minus_dm, tr = [], [], []
    for i in range(1, n):
        up = candles[i].high - candles[i - 1].high
        down = candles[i - 1].low - candles[i].low
        plus_dm.append(up if up > down and up > 0 else 0.0)
        minus_dm.append(down if down > up and down > 0 else 0.0)
        tr.append(max(
            candles[i].high - candles[i].low,
            abs(candles[i].high - candles[i - 1].close),
            abs(candles[i].low - candles[i - 1].close)
        ))

    atr_s = wilder_series(tr, period)
    plus_s = wilder_series(plus_dm, period)
    minus_s = wilder_series(minus_dm, period)

    plus_di, minus_di, dx = [None], [None], [None]
    for i in range(len(atr_s)):
        if atr_s[i] is None or atr_s[i] == 0:
            plus_di.append(None)
            minus_di.append(None)
            dx.append(None)
            continue
        pdi = 100 * plus_s[i] / atr_s[i]
        mdi = 100 * minus_s[i] / atr_s[i]
        plus_di.append(pdi)
        minus_di.append(mdi)
        denom = pdi + mdi
        dx.append(100 * abs(pdi - mdi) / denom if denom else 0.0)

    adx_s = wilder_series([d if d is not None else 0.0 for d in dx[1:]], period)
    adx_full = [None] + adx_s
    while len(adx_full) < n:
        adx_full.append(None)
    while len(plus_di) < n:
        plus_di.append(None)
        minus_di.append(None)

    return adx_full[:n], plus_di[:n], minus_di[:n]


def supertrend(candles, period=10, mult=3.0):
    """
    Return (supertrend_line, direction) series.
    direction: 1 = uptrend, -1 = downtrend.
    """
    atr_s = atr_series(candles, period)
    st, direction = [], []
    prev_st, prev_dir = None, 1

    for i, c in enumerate(candles):
        if atr_s[i] is None:
            st.append(None)
            direction.append(None)
            continue

        hl2 = (c.high + c.low) / 2
        basic_upper = hl2 + mult * atr_s[i]
        basic_lower = hl2 - mult * atr_s[i]

        if prev_st is None:
            curr_dir = 1 if c.close >= hl2 else -1
            curr_st = basic_lower if curr_dir == 1 else basic_upper
        else:
            if prev_dir == 1:  # previous uptrend
                final_lower = max(basic_lower, prev_st)
                if c.close < final_lower:
                    curr_dir = -1
                    curr_st = basic_upper
                else:
                    curr_dir = 1
                    curr_st = final_lower
            else:  # previous downtrend
                final_upper = min(basic_upper, prev_st)
                if c.close > final_upper:
                    curr_dir = 1
                    curr_st = basic_lower
                else:
                    curr_dir = -1
                    curr_st = final_upper

        st.append(curr_st)
        direction.append(curr_dir)
        prev_st, prev_dir = curr_st, curr_dir

    return st, direction


def highest(values, period):
    out = []
    for i in range(len(values)):
        if i < period - 1:
            out.append(None)
        else:
            out.append(max(values[i - period + 1:i + 1]))
    return out


def lowest(values, period):
    out = []
    for i in range(len(values)):
        if i < period - 1:
            out.append(None)
        else:
            out.append(min(values[i - period + 1:i + 1]))
    return out
