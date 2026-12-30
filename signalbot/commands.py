from .config import TIMEFRAMES
from .market import fetch_candles
from .scanner import scan
from .strategy import STRATEGIES, STRATEGY_INFO, DEFAULT_STRATEGY

HELP = (
    "/add BTCUSDT\n"
    "/remove BTCUSDT\n"
    "/list\n"
    "/tf 1h  (5m 15m 1h 4h 1d)\n"
    "/strategy — show available strategies\n"
    "/strategy score — change strategy\n"
    "/scan — check now\n"
)


def handle(text, state, send, fetch=fetch_candles, photo=None):
    command, _, arg = text.strip().partition(" ")
    command, arg = command.lower(), arg.strip()
    pair = arg.upper().replace("/", "")

    if command == "/add" and pair:
        try:
            fetch(pair, "1h", 2)
        except Exception:
            return send(f"Could not load {pair}")
        if pair not in state.pairs:
            state.pairs.append(pair)
        state.save()
        send(f"Added {pair}")
    elif command == "/remove" and pair in state.pairs:
        state.pairs.remove(pair)
        state.save()
        send(f"Removed {pair}")
    elif command == "/list":
        strat = getattr(state, "strategy", DEFAULT_STRATEGY)
        lines = [
            f"Timeframe: {state.timeframe}",
            f"Strategy: {strat}",
            "",
            "Pairs:" if state.pairs else "No pairs",
        ]
        lines += state.pairs or []
        send("\n".join(lines))
    elif command == "/tf" and arg.lower() in TIMEFRAMES:
        state.timeframe = arg.lower()
        state.save()
        send(f"Timeframe set to {state.timeframe}")
    elif command == "/strategy":
        name = arg.lower()
        if not name:
            # Show current + available
            current = getattr(state, "strategy", DEFAULT_STRATEGY)
            lines = [f"Current strategy: {current}", ""]
            for key, desc in STRATEGY_INFO.items():
                mark = "✅ " if key == current else "   "
                lines.append(f"{mark}{key} — {desc}")
            lines.append("\nUse /strategy <name> to switch")
            send("\n".join(lines))
        elif name in STRATEGIES:
            state.strategy = name
            state.save()
            send(f"Strategy set to {name}\n{STRATEGY_INFO[name]}")
        else:
            send(f"Unknown strategy. Available: {', '.join(STRATEGIES)}")
    elif command == "/scan":
        scan(state, send, manual=True, fetch=fetch, photo=photo)
    else:
        send(HELP)
