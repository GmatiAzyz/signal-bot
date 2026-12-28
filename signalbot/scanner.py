import logging

from .analysis import AHEAD, HIGHER
from .market import fetch_candles
from .strategy import run_strategy, STRATEGY_INFO

try:
    from .chart import draw
except ImportError:  # matplotlib not installed: text reports only
    draw = None

log = logging.getLogger(__name__)


def level(name, value, price):
    return f"{name}: none found" if value is None else \
        f"{name}: {value:.8g} ({100 * (value / price - 1):+.1f}%)"


def format_report(pair, timeframe, r, strategy_name, note=""):
    """Format a SignalResult for Telegram."""
    header = f"📊 {pair} {timeframe} [{strategy_name}]: {r.side or 'WAIT'}"
    if r.score:
        header += f" (score {r.score:+d})"
    lines = [header]
    if note:
        lines.append(f"⚠️ {note}")
    if r.reason:
        lines.append(f"Reason: {r.reason}")
    lines.append(f"Price: {r.price:.8g}")
    lines.append(f"RSI: {r.rsi:.0f}")

    # Score-strategy extras
    extras = r.extras or {}
    if "trend" in extras:
        lines.append(f"Trend: {extras['trend']} | Higher TF: {extras.get('higher', '?')}")
        lines.append(f"Momentum: {extras.get('momentum', '?')} | Vol: {extras.get('volume', 0):.1f}x")
        lines.append(level("Resistance", extras.get("resistance"), r.price))
        lines.append(level("Support", extras.get("support"), r.price))
        hist = extras.get("history")
        if hist:
            lines.append(f"History: {hist[0]} similar, {hist[1]}% higher after {AHEAD} candles")
        else:
            lines.append("History: too few similar setups")

    # Other strategy extras (compact)
    for key in ("adx", "supertrend", "bb_upper", "bb_lower", "stoch_k", "macd", "hist"):
        if key in extras and extras[key] is not None:
            val = extras[key]
            lines.append(f"{key}: {val:.4g}" if isinstance(val, float) else f"{key}: {val}")

    if r.side:
        lines.append(f"Stop: {r.stop:.8g} | Target: {r.target:.8g}")

    return "\n".join(lines)


def broken_level(candles, extras):
    """Detect support/resistance break (only meaningful for score strategy)."""
    support = extras.get("support")
    resistance = extras.get("resistance")
    if not support and not resistance:
        return ""
    before = candles[-2].close
    if support and before < support:
        return f"Broke above {support:.8g}"
    if resistance and before > resistance:
        return f"Broke below {resistance:.8g}"
    return ""


def scan(state, send, manual=False, fetch=fetch_candles, photo=None):
    if manual and not state.pairs:
        send("No pairs yet. Use /add BTCUSDT")
        return

    strategy_name = getattr(state, "strategy", "score")
    for pair in state.pairs:
        try:
            tf = state.timeframe
            candles = fetch(pair, tf, 1000)
            higher = None
            if strategy_name == "score":
                higher_tf = HIGHER.get(tf, "4h")
                higher = fetch(pair, higher_tf, 300)

            r = run_strategy(strategy_name, candles, higher)
            key = f"{pair}:{tf}:{strategy_name}"
            old = state.sent.get(key)
            old = old if isinstance(old, dict) else {}

            note = broken_level(candles, r.extras) if r.extras else ""
            new = old.get("candle") != r.candle and (note or (r.side and r.side != old.get("side")))

            if not (manual or new):
                if old.get("side") and not r.side:
                    state.sent[key] = {"candle": r.candle, "side": None}
                    state.save()
                continue

            text = format_report(pair, tf, r, strategy_name, note)

            try:
                if draw and photo:
                    path = draw(pair, tf, candles, r, strategy=strategy_name)
                    if path:
                        photo(path, text)
                    else:
                        send(text)
                else:
                    send(text)
            except Exception as error:
                log.warning("chart failed for %s: %s", pair, type(error).__name__)
                send(text)

            state.sent[key] = {"candle": r.candle, "side": r.side}
            state.save()
        except Exception as error:
            log.warning("scan failed for %s: %s", pair, type(error).__name__)
            if manual:
                send(f"{pair}: could not scan ({type(error).__name__})")
