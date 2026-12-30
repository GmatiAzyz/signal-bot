"""Strategy registry and individual strategy implementations."""

from dataclasses import dataclass, field
from typing import Optional, Callable, Dict, List

from .indicators import (
    atr, ema, rsi, bollinger, stochastic, macd, adx, supertrend,
    ichimoku, vwap, obv, stochastic_rsi, cci, mfi, donchian,
    williams_r, roc, chaikin_money_flow
)

from .analysis import analyze as score_analyze, Report as ScoreReport


@dataclass
class SignalResult:
    side: Optional[str]
    price: float
    rsi: float
    atr: float
    candle: int
    name: str = ""
    score: int = 0
    reason: str = ""
    extras: dict = field(default_factory=dict)

    @property
    def stop(self):
        d = 1 if self.side == "BUY" else -1
        return self.price - d * 1.5 * self.atr

    @property
    def target(self):
        d = 1 if self.side == "BUY" else -1
        return self.price + d * 3 * self.atr


def _closes(candles):
    return [c.close for c in candles]


def _volume(candle):
    return float(getattr(candle, "volume", 0) or 0)


def _result(candles, side, name, reason="", score=0, extras=None):
    closes = _closes(candles)

    return SignalResult(
        side=side,
        price=closes[-1],
        rsi=rsi(closes),
        atr=atr(candles),
        candle=candles[-1].close_time,
        name=name,
        score=score if side else 0,
        reason=reason,
        extras=extras or {}
    )


# ─── Existing strategies ──────────────────────────────────────────

def strategy_ema_cross(candles, higher_candles=None):
    """EMA 20/50 crossover filtered by RSI."""

    if len(candles) < 60:
        raise ValueError("not enough history")

    closes = _closes(candles)
    fast = ema(closes, 20)
    slow = ema(closes, 50)
    strength = rsi(closes)

    side, reason = None, ""

    if fast[-2] <= slow[-2] and fast[-1] > slow[-1] and strength < 70:
        side = "BUY"
        reason = "EMA20 crossed above EMA50, RSI not overbought"

    elif fast[-2] >= slow[-2] and fast[-1] < slow[-1] and strength > 30:
        side = "SELL"
        reason = "EMA20 crossed below EMA50, RSI not oversold"

    return _result(candles, side, "ema_cross", reason, 40)


def strategy_score(candles, higher_candles=None):
    """Original multi-factor scoring system."""

    if higher_candles is None:
        higher_candles = candles

    report: ScoreReport = score_analyze(candles, higher_candles)

    reason_parts = [
        f"trend={report.trend}",
        f"higher={report.higher}",
        f"RSI={report.rsi:.0f}",
        f"mom={report.momentum}",
        f"vol={report.volume:.1f}x"
    ]

    return SignalResult(
        side=report.side,
        price=report.price,
        rsi=report.rsi,
        atr=report.atr,
        candle=report.candle,
        name="score",
        score=report.score,
        reason=", ".join(reason_parts),
        extras={
            "trend": report.trend,
            "higher": report.higher,
            "momentum": report.momentum,
            "volume": report.volume,
            "support": report.support,
            "resistance": report.resistance,
            "history": report.history,
        }
    )


def strategy_bollinger(candles, higher_candles=None):
    """Bollinger mean reversion with RSI."""

    if len(candles) < 50:
        raise ValueError("not enough history")

    closes = _closes(candles)
    mid, upper, lower = bollinger(closes, 20, 2.0)

    strength = rsi(closes)
    price = closes[-1]
    side, reason = None, ""

    if lower[-1] is not None and price <= lower[-1] and strength < 35:
        side = "BUY"
        reason = "Price at lower Bollinger Band, RSI oversold"

    elif upper[-1] is not None and price >= upper[-1] and strength > 65:
        side = "SELL"
        reason = "Price at upper Bollinger Band, RSI overbought"

    return _result(
        candles, side, "bollinger", reason, 50,
        {"bb_mid": mid[-1], "bb_upper": upper[-1], "bb_lower": lower[-1]}
    )


def strategy_supertrend(candles, higher_candles=None):
    """Supertrend direction change with ADX filter."""

    if len(candles) < 40:
        raise ValueError("not enough history")

    st, direction = supertrend(candles, 10, 3.0)
    adx_s, plus_di, minus_di = adx(candles, 14)

    strength = rsi(_closes(candles))
    side, reason = None, ""

    curr_dir = direction[-1]
    prev_dir = direction[-2]
    adx_val = adx_s[-1]

    if curr_dir is not None and prev_dir is not None and adx_val is not None:
        if prev_dir == -1 and curr_dir == 1 and adx_val >= 20:
            side = "BUY"
            reason = f"Supertrend flipped UP, ADX {adx_val:.0f}"

        elif prev_dir == 1 and curr_dir == -1 and adx_val >= 20:
            side = "SELL"
            reason = f"Supertrend flipped DOWN, ADX {adx_val:.0f}"

    return _result(
        candles, side, "supertrend", reason, int(adx_val or 0),
        {"supertrend": st[-1], "adx": adx_val, "direction": curr_dir}
    )


def strategy_stoch_rsi(candles, higher_candles=None):
    """Stochastic oscillator cross in extreme zones with RSI."""

    if len(candles) < 40:
        raise ValueError("not enough history")

    k, d = stochastic(candles, 14, 3)
    strength = rsi(_closes(candles))
    side, reason = None, ""

    if k[-1] is not None and d[-1] is not None:
        if (
            k[-2] is not None
            and d[-2] is not None
            and k[-2] <= d[-2]
            and k[-1] > d[-1]
            and k[-1] < 25
            and strength < 40
        ):
            side = "BUY"
            reason = "Stochastic crossed up in oversold territory"

        elif (
            k[-2] is not None
            and d[-2] is not None
            and k[-2] >= d[-2]
            and k[-1] < d[-1]
            and k[-1] > 75
            and strength > 60
        ):
            side = "SELL"
            reason = "Stochastic crossed down in overbought territory"

    return _result(
        candles, side, "stoch_rsi", reason, 45,
        {"stoch_k": k[-1], "stoch_d": d[-1]}
    )


def strategy_macd(candles, higher_candles=None):
    """MACD crossover with histogram confirmation."""

    if len(candles) < 50:
        raise ValueError("not enough history")

    closes = _closes(candles)
    macd_line, signal_line, hist = macd(closes)

    strength = rsi(closes)
    side, reason = None, ""

    if (
        macd_line[-2] <= signal_line[-2]
        and macd_line[-1] > signal_line[-1]
        and hist[-1] > 0
        and strength < 70
    ):
        side = "BUY"
        reason = "MACD crossed above signal, histogram positive"

    elif (
        macd_line[-2] >= signal_line[-2]
        and macd_line[-1] < signal_line[-1]
        and hist[-1] < 0
        and strength > 30
    ):
        side = "SELL"
        reason = "MACD crossed below signal, histogram negative"

    return _result(
        candles, side, "macd", reason, 40,
        {"macd": macd_line[-1], "signal": signal_line[-1], "hist": hist[-1]}
    )


# ─── Ten new strategies ───────────────────────────────────────────

def strategy_rsi_divergence(candles, higher_candles=None):
    """Regular bullish/bearish RSI divergence."""

    if len(candles) < 40:
        raise ValueError("not enough history")

    from .indicators import rsi_series

    values = rsi_series(_closes(candles))

    lows = [
        i for i in range(2, len(candles) - 2)
        if candles[i].low <= candles[i - 1].low
        and candles[i].low < candles[i + 1].low
    ]

    highs = [
        i for i in range(2, len(candles) - 2)
        if candles[i].high >= candles[i - 1].high
        and candles[i].high > candles[i + 1].high
    ]

    side, reason = None, ""

    if len(lows) >= 2:
        a, b = lows[-2:]

        if (
            b >= len(candles) - 8
            and candles[b].low < candles[a].low
            and values[b] > values[a]
        ):
            side = "BUY"
            reason = "Bullish RSI divergence"

    if side is None and len(highs) >= 2:
        a, b = highs[-2:]

        if (
            b >= len(candles) - 8
            and candles[b].high > candles[a].high
            and values[b] < values[a]
        ):
            side = "SELL"
            reason = "Bearish RSI divergence"

    return _result(candles, side, "rsi_divergence", reason, 55)


def strategy_donchian_breakout(candles, higher_candles=None):
    """20-candle Donchian breakout with volume confirmation."""

    if len(candles) < 25:
        raise ValueError("not enough history")

    upper, _, lower = donchian(candles[:-1], 20)

    price = candles[-1].close
    avg_volume = sum(_volume(c) for c in candles[-21:-1]) / 20

    volume_ok = (
        avg_volume <= 0
        or _volume(candles[-1]) >= avg_volume
    )

    side, reason = None, ""

    if upper[-1] is not None and price > upper[-1] and volume_ok:
        side = "BUY"
        reason = "Close broke above previous Donchian high"

    elif lower[-1] is not None and price < lower[-1] and volume_ok:
        side = "SELL"
        reason = "Close broke below previous Donchian low"

    return _result(
        candles, side, "donchian_breakout", reason, 60,
        {"upper": upper[-1], "lower": lower[-1]}
    )


def strategy_adx_trend(candles, higher_candles=None):
    """Strong directional trend confirmed by ADX, DI and EMA."""

    if len(candles) < 60:
        raise ValueError("not enough history")

    av, pdi, mdi = adx(candles, 14)
    closes = _closes(candles)

    fast = ema(closes, 20)
    slow = ema(closes, 50)

    side, reason = None, ""

    if (
        av[-1] is not None
        and pdi[-1] is not None
        and mdi[-1] is not None
        and av[-1] >= 20
    ):
        if pdi[-1] > mdi[-1] and fast[-1] > slow[-1]:
            side = "BUY"
            reason = f"Strong bullish trend, ADX {av[-1]:.1f}"

        elif mdi[-1] > pdi[-1] and fast[-1] < slow[-1]:
            side = "SELL"
            reason = f"Strong bearish trend, ADX {av[-1]:.1f}"

    return _result(
        candles, side, "adx_trend", reason, int(av[-1] or 0),
        {"adx": av[-1], "plus_di": pdi[-1], "minus_di": mdi[-1]}
    )


def strategy_vwap_reversion(candles, higher_candles=None):
    """Mean reversion around rolling VWAP."""

    if len(candles) < 20:
        raise ValueError("not enough history")

    vw = vwap(candles, 20)[-1]
    closes = _closes(candles)
    price = closes[-1]
    strength = rsi(closes)

    side, reason = None, ""

    if vw is not None and vw != 0:
        deviation = (price - vw) / vw * 100

        if deviation <= -1 and strength <= 35:
            side = "BUY"
            reason = f"{deviation:.2f}% below rolling VWAP"

        elif deviation >= 1 and strength >= 65:
            side = "SELL"
            reason = f"{deviation:.2f}% above rolling VWAP"

    return _result(
        candles, side, "vwap_reversion", reason, 50,
        {"vwap": vw}
    )


def strategy_ichimoku(candles, higher_candles=None):
    """Ichimoku cloud breakout and Tenkan/Kijun alignment."""

    if len(candles) < 55:
        raise ValueError("not enough history")

    tenkan, kijun, span_a, span_b, _ = ichimoku(candles)

    price = candles[-1].close
    side, reason = None, ""

    if all(x is not None for x in (
        tenkan[-1], kijun[-1], span_a[-1], span_b[-1]
    )):
        cloud_top = max(span_a[-1], span_b[-1])
        cloud_bottom = min(span_a[-1], span_b[-1])

        if price > cloud_top and tenkan[-1] > kijun[-1]:
            side = "BUY"
            reason = "Price above Ichimoku cloud, Tenkan above Kijun"

        elif price < cloud_bottom and tenkan[-1] < kijun[-1]:
            side = "SELL"
            reason = "Price below Ichimoku cloud, Tenkan below Kijun"

    return _result(
        candles, side, "ichimoku", reason, 55,
        {
            "tenkan": tenkan[-1],
            "kijun": kijun[-1],
            "cloud_a": span_a[-1],
            "cloud_b": span_b[-1]
        }
    )


def strategy_volume_breakout(candles, higher_candles=None):
    """Price breakout confirmed by 1.5x average volume."""

    if len(candles) < 22:
        raise ValueError("not enough history")

    previous = candles[-21:-1]
    current = candles[-1]

    avg_volume = sum(_volume(c) for c in previous) / 20
    ratio = _volume(current) / avg_volume if avg_volume > 0 else 0

    prior_high = max(c.high for c in previous)
    prior_low = min(c.low for c in previous)

    side, reason = None, ""

    if ratio >= 1.5 and current.close > prior_high:
        side = "BUY"
        reason = f"Upside breakout with {ratio:.2f}x volume"

    elif ratio >= 1.5 and current.close < prior_low:
        side = "SELL"
        reason = f"Downside breakout with {ratio:.2f}x volume"

    return _result(
        candles, side, "volume_breakout", reason, 60,
        {"volume_ratio": ratio}
    )


def strategy_cci_reversal(candles, higher_candles=None):
    """CCI recovery from oversold or overbought territory."""

    if len(candles) < 22:
        raise ValueError("not enough history")

    values = cci(candles, 20)
    previous, current = values[-2], values[-1]

    side, reason = None, ""

    if previous is not None and current is not None:
        if previous < -100 <= current:
            side = "BUY"
            reason = "CCI recovered above -100"

        elif previous > 100 >= current:
            side = "SELL"
            reason = "CCI fell below +100"

    return _result(
        candles, side, "cci_reversal", reason, 45,
        {"cci": current}
    )


def strategy_mfi_flow(candles, higher_candles=None):
    """MFI reversal from extreme zones."""

    if len(candles) < 16:
        raise ValueError("not enough history")

    values = mfi(candles, 14)
    previous, current = values[-2], values[-1]

    side, reason = None, ""

    if previous is not None and current is not None:
        if previous < 20 <= current and candles[-1].close > candles[-2].close:
            side = "BUY"
            reason = "MFI recovered above 20"

        elif previous > 80 >= current and candles[-1].close < candles[-2].close:
            side = "SELL"
            reason = "MFI fell below 80"

    return _result(
        candles, side, "mfi_flow", reason, 45,
        {"mfi": current}
    )


def strategy_williams_reversal(candles, higher_candles=None):
    """Williams %R exits overbought/oversold territory."""

    if len(candles) < 16:
        raise ValueError("not enough history")

    values = williams_r(candles, 14)
    previous, current = values[-2], values[-1]

    side, reason = None, ""

    if previous is not None and current is not None:
        if previous <= -80 < current:
            side = "BUY"
            reason = "Williams %R exited oversold territory"

        elif previous >= -20 > current:
            side = "SELL"
            reason = "Williams %R exited overbought territory"

    return _result(
        candles, side, "williams_reversal", reason, 40,
        {"williams_r": current}
    )


def strategy_roc_momentum(candles, higher_candles=None):
    """ROC zero-line crossover with EMA trend confirmation."""

    if len(candles) < 55:
        raise ValueError("not enough history")

    closes = _closes(candles)
    values = roc(closes, 12)

    previous, current = values[-2], values[-1]

    fast = ema(closes, 20)
    slow = ema(closes, 50)

    side, reason = None, ""

    if previous is not None and current is not None:
        if previous <= 0 < current and fast[-1] > slow[-1]:
            side = "BUY"
            reason = f"ROC crossed positive ({current:.2f}%)"

        elif previous >= 0 > current and fast[-1] < slow[-1]:
            side = "SELL"
            reason = f"ROC crossed negative ({current:.2f}%)"

    return _result(
        candles, side, "roc_momentum", reason, 45,
        {"roc": current}
    )


# ─── Strategy registry ────────────────────────────────────────────

STRATEGIES: Dict[str, Callable] = {
    # Existing
    "score": strategy_score,
    "ema_cross": strategy_ema_cross,
    "bollinger": strategy_bollinger,
    "supertrend": strategy_supertrend,
    "stoch_rsi": strategy_stoch_rsi,
    "macd": strategy_macd,

    # New
    "rsi_divergence": strategy_rsi_divergence,
    "donchian_breakout": strategy_donchian_breakout,
    "adx_trend": strategy_adx_trend,
    "vwap_reversion": strategy_vwap_reversion,
    "ichimoku": strategy_ichimoku,
    "volume_breakout": strategy_volume_breakout,
    "cci_reversal": strategy_cci_reversal,
    "mfi_flow": strategy_mfi_flow,
    "williams_reversal": strategy_williams_reversal,
    "roc_momentum": strategy_roc_momentum,
}


STRATEGY_INFO = {
    "score": "Multi-factor score (trend + MACD + RSI + volume + S/R)",
    "ema_cross": "Classic EMA 20/50 crossover + RSI filter",
    "bollinger": "Bollinger mean reversion + RSI extreme",
    "supertrend": "Supertrend reversal filtered by ADX",
    "stoch_rsi": "Stochastic crossover in extreme zones",
    "macd": "MACD / signal crossover + histogram",

    "rsi_divergence": "Bullish/bearish divergence between price and RSI",
    "donchian_breakout": "20-candle Donchian breakout + volume",
    "adx_trend": "ADX strength + DI direction + EMA trend",
    "vwap_reversion": "Mean reversion around rolling VWAP",
    "ichimoku": "Cloud breakout + Tenkan/Kijun confirmation",
    "volume_breakout": "Price breakout confirmed by elevated volume",
    "cci_reversal": "CCI recovery from extreme zones",
    "mfi_flow": "Money Flow Index reversal",
    "williams_reversal": "Williams %R exits extreme zones",
    "roc_momentum": "ROC zero-line crossover + EMA confirmation",
}


DEFAULT_STRATEGY = "score"


def get_strategy(name: str) -> Callable:
    return STRATEGIES.get(name, STRATEGIES[DEFAULT_STRATEGY])


def list_strategies() -> List[str]:
    return list(STRATEGIES.keys())


def run_strategy(name: str, candles, higher_candles=None) -> SignalResult:
    fn = get_strategy(name)
    return fn(candles, higher_candles)
