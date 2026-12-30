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
    if len(values) < period:
        return sum(values) / len(values) if values else 0.0
    avg = sum(values[:period]) / period
    for value in values[period:]:
        avg = (avg * (period - 1) + value) / period
    return avg


def wilder_series(values, period):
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
    ranges = [
        max(c.high - c.low,
            abs(c.high - p.close),
            abs(c.low - p.close))
        for p, c in zip(candles, candles[1:])
    ]
    return wilder(ranges, period)


def atr_series(candles, period=14):
    ranges = [
        max(c.high - c.low,
            abs(c.high - p.close),
            abs(c.low - p.close))
        for p, c in zip(candles, candles[1:])
    ]
    return [None] + wilder_series(ranges, period)


def bollinger(closes, period=20, mult=2.0):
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
    k_values = []

    for i in range(len(candles)):
        if i < k_period - 1:
            k_values.append(None)
            continue

        window = candles[i - k_period + 1:i + 1]
        highest_price = max(c.high for c in window)
        lowest_price = min(c.low for c in window)

        if highest_price == lowest_price:
            k_values.append(50.0)
        else:
            k_values.append(
                100 * (candles[i].close - lowest_price)
                / (highest_price - lowest_price)
            )

    d_values = sma(
        [v if v is not None else 50.0 for v in k_values],
        d_period
    )
    d_values = [
        None if k is None else d
        for k, d in zip(k_values, d_values)
    ]

    return k_values, d_values


def macd(closes, fast=12, slow=26, signal=9):
    fast_ema = ema(closes, fast)
    slow_ema = ema(closes, slow)
    macd_line = [a - b for a, b in zip(fast_ema, slow_ema)]
    signal_line = ema(macd_line, signal)
    hist = [m - s for m, s in zip(macd_line, signal_line)]
    return macd_line, signal_line, hist


def adx(candles, period=14):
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

    plus_di = [None]
    minus_di = [None]
    dx = [None]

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

    adx_s = wilder_series(
        [d if d is not None else 0.0 for d in dx[period:]],
        period
    )

    adx_full = [None] * period + adx_s

    while len(adx_full) < n:
        adx_full.append(None)

    while len(plus_di) < n:
        plus_di.append(None)
        minus_di.append(None)

    return adx_full[:n], plus_di[:n], minus_di[:n]


def supertrend(candles, period=10, mult=3.0):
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
            if prev_dir == 1:
                final_lower = max(basic_lower, prev_st)
                if c.close < final_lower:
                    curr_dir = -1
                    curr_st = basic_upper
                else:
                    curr_dir = 1
                    curr_st = final_lower
            else:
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
        out.append(
            None if i < period - 1
            else max(values[i - period + 1:i + 1])
        )
    return out


def lowest(values, period):
    out = []
    for i in range(len(values)):
        out.append(
            None if i < period - 1
            else min(values[i - period + 1:i + 1])
        )
    return out


# ─── New indicators ────────────────────────────────────────────────

def ichimoku(candles, tenkan_period=9, kijun_period=26,
             senkou_b_period=52):
    """Ichimoku lines. Spans are unshifted to prevent lookahead."""

    highs = [c.high for c in candles]
    lows = [c.low for c in candles]

    def midpoint(period):
        hi = highest(highs, period)
        lo = lowest(lows, period)
        return [
            None if h is None or l is None else (h + l) / 2
            for h, l in zip(hi, lo)
        ]

    tenkan = midpoint(tenkan_period)
    kijun = midpoint(kijun_period)
    span_b = midpoint(senkou_b_period)

    span_a = [
        None if a is None or b is None else (a + b) / 2
        for a, b in zip(tenkan, kijun)
    ]

    chikou = [c.close for c in candles]

    return tenkan, kijun, span_a, span_b, chikou


def vwap(candles, period=20):
    """Rolling VWAP using candle typical price and volume."""

    result = []

    for i in range(len(candles)):
        window = candles[max(0, i - period + 1):i + 1]

        volumes = [
            max(float(getattr(c, "volume", 0) or 0), 0)
            for c in window
        ]

        total = sum(volumes)

        if total <= 0:
            result.append(None)
            continue

        weighted = sum(
            ((c.high + c.low + c.close) / 3) * volume
            for c, volume in zip(window, volumes)
        )

        result.append(weighted / total)

    return result


def obv(candles):
    """On-Balance Volume."""

    if not candles:
        return []

    result = [0.0]

    for previous, current in zip(candles, candles[1:]):
        volume = float(getattr(current, "volume", 0) or 0)

        if current.close > previous.close:
            result.append(result[-1] + volume)
        elif current.close < previous.close:
            result.append(result[-1] - volume)
        else:
            result.append(result[-1])

    return result


def stochastic_rsi(closes, rsi_period=14, stoch_period=14,
                   smooth_k=3, smooth_d=3):
    """Stochastic RSI, returning K and D."""

    values = rsi_series(closes, rsi_period)
    raw = []

    for i, value in enumerate(values):
        window = values[max(0, i - stoch_period + 1):i + 1]

        if len(window) < stoch_period:
            raw.append(None)
            continue

        low = min(window)
        high = max(window)

        raw.append(
            50.0 if high == low
            else 100 * (value - low) / (high - low)
        )

    def smooth(series, period):
        result = []

        for i in range(len(series)):
            window = series[max(0, i - period + 1):i + 1]

            if len(window) < period or any(v is None for v in window):
                result.append(None)
            else:
                result.append(sum(window) / period)

        return result

    k = smooth(raw, smooth_k)
    d = smooth(k, smooth_d)

    return k, d


def cci(candles, period=20):
    """Commodity Channel Index."""

    typical = [
        (c.high + c.low + c.close) / 3
        for c in candles
    ]

    result = [None] * len(candles)

    for i in range(period - 1, len(candles)):
        window = typical[i - period + 1:i + 1]
        mean = sum(window) / period
        deviation = sum(abs(x - mean) for x in window) / period

        result[i] = (
            (typical[i] - mean) / (0.015 * deviation)
            if deviation else 0.0
        )

    return result


def mfi(candles, period=14):
    """Money Flow Index."""

    result = [None] * len(candles)

    typical = [
        (c.high + c.low + c.close) / 3
        for c in candles
    ]

    flow = [
        typical[i] * float(getattr(c, "volume", 0) or 0)
        for i, c in enumerate(candles)
    ]

    for i in range(period, len(candles)):
        positive = 0.0
        negative = 0.0

        for j in range(i - period + 1, i + 1):
            if typical[j] > typical[j - 1]:
                positive += flow[j]
            elif typical[j] < typical[j - 1]:
                negative += flow[j]

        if negative == 0:
            result[i] = 100.0 if positive > 0 else 50.0
        elif positive == 0:
            result[i] = 0.0
        else:
            result[i] = 100 - 100 / (1 + positive / negative)

    return result


def donchian(candles, period=20):
    """Donchian upper, middle and lower channels."""

    upper = highest([c.high for c in candles], period)
    lower = lowest([c.low for c in candles], period)

    middle = [
        None if h is None or l is None else (h + l) / 2
        for h, l in zip(upper, lower)
    ]

    return upper, middle, lower


def williams_r(candles, period=14):
    """Williams %R, ranging from -100 to 0."""

    upper = highest([c.high for c in candles], period)
    lower = lowest([c.low for c in candles], period)

    result = []

    for candle, high, low in zip(candles, upper, lower):
        if high is None or low is None or high == low:
            result.append(None)
        else:
            result.append(
                -100 * (high - candle.close) / (high - low)
            )

    return result


def roc(closes, period=12):
    """Rate of Change percentage."""

    result = [None] * len(closes)

    for i in range(period, len(closes)):
        base = closes[i - period]

        result[i] = (
            None if base == 0
            else 100 * (closes[i] - base) / base
        )

    return result


def chaikin_money_flow(candles, period=20):
    """Chaikin Money Flow."""

    result = [None] * len(candles)

    for i in range(period - 1, len(candles)):
        window = candles[i - period + 1:i + 1]

        volume_sum = sum(
            float(getattr(c, "volume", 0) or 0)
            for c in window
        )

        if volume_sum <= 0:
            continue

        weighted_flow = 0.0

        for c in window:
            spread = c.high - c.low

            multiplier = (
                0.0 if spread == 0
                else ((c.close - c.low) - (c.high - c.close)) / spread
            )

            weighted_flow += (
                multiplier * float(getattr(c, "volume", 0) or 0)
            )

        result[i] = weighted_flow / volume_sum

    return result
