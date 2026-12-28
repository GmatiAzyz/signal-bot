"""
Strategy registry and individual strategy implementations.

Each strategy receives candles (+ optional higher-TF candles) and returns a
SignalResult. The scanner picks the active strategy from state.
"""

from dataclasses import dataclass, field
from typing import Optional, Callable, Dict, List

from .indicators import (
    atr, ema, rsi, bollinger, stochastic, macd, adx, supertrend
)
from .analysis import analyze as score_analyze, Report as ScoreReport


@dataclass
class SignalResult:
    side: Optional[str]          # "BUY", "SELL", or None
    price: float
    rsi: float
    atr: float
    candle: int
    name: str = ""               # strategy name
    score: int = 0               # optional strength (-100..100)
    reason: str = ""             # short human explanation
    extras: dict = field(default_factory=dict)

    @property
    def stop(self):
        d = 1 if self.side == "BUY" else -1
        return self.price - d * 1.5 * self.atr

    @property
    def target(self):
        d = 1 if self.side == "BUY" else -1
        return self.price + d * 3 * self.atr


# ─── Individual strategies ───────────────────────────────────────────────────

def strategy_ema_cross(candles, higher_candles=None) -> SignalResult:
    """Classic EMA 20/50 crossover filtered by RSI."""
    if len(candles) < 60:
        raise ValueError("not enough history")
    closes = [c.close for c in candles]
    fast = ema(closes, 20)
    slow = ema(closes, 50)
    strength = rsi(closes)
    side = None
    reason = ""
    if fast[-2] <= slow[-2] and fast[-1] > slow[-1] and strength < 70:
        side = "BUY"
        reason = "EMA20 crossed above EMA50, RSI not overbought"
    elif fast[-2] >= slow[-2] and fast[-1] < slow[-1] and strength > 30:
        side = "SELL"
        reason = "EMA20 crossed below EMA50, RSI not oversold"
    return SignalResult(
        side=side, price=closes[-1], rsi=strength, atr=atr(candles),
        candle=candles[-1].close_time, name="ema_cross", reason=reason,
        score=40 if side else 0
    )


def strategy_score(candles, higher_candles=None) -> SignalResult:
    """Original multi-factor score system (kept as default)."""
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


def strategy_bollinger(candles, higher_candles=None) -> SignalResult:
    """Mean-reversion: price touches outer Bollinger band + RSI extreme."""
    if len(candles) < 50:
        raise ValueError("not enough history")
    closes = [c.close for c in candles]
    mid, upper, lower = bollinger(closes, 20, 2.0)
    strength = rsi(closes)
    price = closes[-1]
    side, reason = None, ""

    if lower[-1] is not None and price <= lower[-1] and strength < 35:
        side = "BUY"
        reason = f"Price at lower BB ({lower[-1]:.6g}), RSI {strength:.0f}"
    elif upper[-1] is not None and price >= upper[-1] and strength > 65:
        side = "SELL"
        reason = f"Price at upper BB ({upper[-1]:.6g}), RSI {strength:.0f}"

    return SignalResult(
        side=side, price=price, rsi=strength, atr=atr(candles),
        candle=candles[-1].close_time, name="bollinger", reason=reason,
        score=50 if side else 0,
        extras={"bb_mid": mid[-1], "bb_upper": upper[-1], "bb_lower": lower[-1]}
    )


def strategy_supertrend(candles, higher_candles=None) -> SignalResult:
    """Supertrend flip + ADX filter (only trade strong trends)."""
    if len(candles) < 40:
        raise ValueError("not enough history")
    st, direction = supertrend(candles, period=10, mult=3.0)
    adx_s, plus_di, minus_di = adx(candles, 14)
    strength = rsi([c.close for c in candles])
    price = candles[-1].close
    side, reason = None, ""

    curr_dir = direction[-1]
    prev_dir = direction[-2] if len(direction) > 1 else None
    adx_val = adx_s[-1]

    if curr_dir is not None and prev_dir is not None and adx_val is not None:
        if prev_dir == -1 and curr_dir == 1 and adx_val >= 20:
            side = "BUY"
            reason = f"Supertrend flipped UP, ADX {adx_val:.0f}"
        elif prev_dir == 1 and curr_dir == -1 and adx_val >= 20:
            side = "SELL"
            reason = f"Supertrend flipped DOWN, ADX {adx_val:.0f}"

    return SignalResult(
        side=side, price=price, rsi=strength, atr=atr(candles),
        candle=candles[-1].close_time, name="supertrend", reason=reason,
        score=int(adx_val or 0) if side else 0,
        extras={"supertrend": st[-1], "adx": adx_val, "direction": curr_dir}
    )


def strategy_stoch_rsi(candles, higher_candles=None) -> SignalResult:
    """Stochastic + RSI confluence for oversold/overbought reversals."""
    if len(candles) < 40:
        raise ValueError("not enough history")
    k, d = stochastic(candles, 14, 3)
    strength = rsi([c.close for c in candles])
    price = candles[-1].close
    side, reason = None, ""

    if k[-1] is not None and d[-1] is not None:
        if (k[-2] is not None and k[-2] <= d[-2] and k[-1] > d[-1]
                and k[-1] < 25 and strength < 40):
            side = "BUY"
            reason = f"Stoch cross up in oversold (K={k[-1]:.0f}), RSI {strength:.0f}"
        elif (k[-2] is not None and k[-2] >= d[-2] and k[-1] < d[-1]
                and k[-1] > 75 and strength > 60):
            side = "SELL"
            reason = f"Stoch cross down in overbought (K={k[-1]:.0f}), RSI {strength:.0f}"

    return SignalResult(
        side=side, price=price, rsi=strength, atr=atr(candles),
        candle=candles[-1].close_time, name="stoch_rsi", reason=reason,
        score=45 if side else 0,
        extras={"stoch_k": k[-1], "stoch_d": d[-1]}
    )


def strategy_macd(candles, higher_candles=None) -> SignalResult:
    """MACD line / signal line crossover with histogram confirmation."""
    if len(candles) < 50:
        raise ValueError("not enough history")
    closes = [c.close for c in candles]
    macd_line, signal_line, hist = macd(closes)
    strength = rsi(closes)
    price = closes[-1]
    side, reason = None, ""

    if (macd_line[-2] <= signal_line[-2] and macd_line[-1] > signal_line[-1]
            and hist[-1] > 0 and strength < 70):
        side = "BUY"
        reason = "MACD crossed above signal, histogram positive"
    elif (macd_line[-2] >= signal_line[-2] and macd_line[-1] < signal_line[-1]
            and hist[-1] < 0 and strength > 30):
        side = "SELL"
        reason = "MACD crossed below signal, histogram negative"

    return SignalResult(
        side=side, price=price, rsi=strength, atr=atr(candles),
        candle=candles[-1].close_time, name="macd", reason=reason,
        score=40 if side else 0,
        extras={"macd": macd_line[-1], "signal": signal_line[-1], "hist": hist[-1]}
    )


# ─── Registry ────────────────────────────────────────────────────────────────

STRATEGIES: Dict[str, Callable] = {
    "score": strategy_score,
    "ema_cross": strategy_ema_cross,
    "bollinger": strategy_bollinger,
    "supertrend": strategy_supertrend,
    "stoch_rsi": strategy_stoch_rsi,
    "macd": strategy_macd,
}

STRATEGY_INFO = {
    "score":       "Multi-factor score (trend + MACD + RSI + volume + S/R)",
    "ema_cross":   "Classic EMA 20/50 crossover + RSI filter",
    "bollinger":   "Mean-reversion at Bollinger bands + RSI extreme",
    "supertrend":  "Supertrend flip filtered by ADX strength",
    "stoch_rsi":   "Stochastic cross in oversold/overbought + RSI",
    "macd":        "MACD / signal line crossover + histogram",
}

DEFAULT_STRATEGY = "score"


def get_strategy(name: str) -> Callable:
    return STRATEGIES.get(name, STRATEGIES[DEFAULT_STRATEGY])


def list_strategies() -> List[str]:
    return list(STRATEGIES.keys())


def run_strategy(name: str, candles, higher_candles=None) -> SignalResult:
    fn = get_strategy(name)
    return fn(candles, higher_candles)
