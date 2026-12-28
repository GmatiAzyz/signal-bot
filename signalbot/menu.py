from .commands import handle
from .config import TIMEFRAMES
from .market import fetch_candles
from .strategy import STRATEGY_INFO, DEFAULT_STRATEGY

POPULAR = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT")
BACK = [("⬅️ Menu", "menu:main")]
COMMANDS = [
    {"command": "menu", "description": "Open the menu"},
    {"command": "scan", "description": "Scan my pairs now"},
    {"command": "list", "description": "Show my pairs"},
    {"command": "strategy", "description": "Choose signal strategy"},
]


def keyboard(rows):
    return {"inline_keyboard": [[{"text": t, "callback_data": d} for t, d in row] for row in rows]}


def grid(buttons, width):
    return [buttons[i:i + width] for i in range(0, len(buttons), width)]


def main_menu():
    return keyboard([
        [("🔍 Scan now", "/scan"), ("📋 My pairs", "/list")],
        [("➕ Add pair", "menu:add"), ("➖ Remove pair", "menu:remove")],
        [("⏱ Timeframe", "menu:tf"), ("🎯 Strategy", "menu:strategy")],
    ])


def respond(text, state, send, fetch=fetch_candles, photo=None):
    """send(text, markup=None) delivers one Telegram message."""
    text = text.strip()
    strategy = getattr(state, "strategy", DEFAULT_STRATEGY)

    if text.lower() in ("/start", "/menu", "/help", "menu:main"):
        return send(
            f"📈 Signal Bot\n"
            f"Pairs: {len(state.pairs)} | TF: {state.timeframe} | Strategy: {strategy}",
            main_menu()
        )

    if text == "menu:add":
        rows = grid([(p, f"/add {p}") for p in POPULAR], 3) + [BACK]
        return send("Tap a pair, or type any symbol (example: ADAUSDT)", keyboard(rows))

    if text == "menu:remove":
        rows = grid([(f"❌ {p}", f"/remove {p}") for p in state.pairs], 2) + [BACK]
        return send("Tap a pair to remove it" if state.pairs else "No pairs yet", keyboard(rows))

    if text == "menu:tf":
        buttons = [(("✅ " if t == state.timeframe else "") + t, f"/tf {t}") for t in TIMEFRAMES]
        return send("Choose a timeframe", keyboard(grid(buttons, 3) + [BACK]))

    if text == "menu:strategy":
        buttons = []
        for name, desc in STRATEGY_INFO.items():
            label = ("✅ " if name == strategy else "") + name
            buttons.append((label, f"/strategy {name}"))
        rows = grid(buttons, 2) + [BACK]
        current_desc = STRATEGY_INFO.get(strategy, "")
        return send(
            f"Current: {strategy}\n{current_desc}\n\nChoose a strategy:",
            keyboard(rows)
        )

    if not text.startswith("/"):
        text = "/add " + text

    replies = []
    handle(text, state, replies.append, fetch=fetch, photo=photo)
    if text == "/scan" and not replies:
        return send("Scan done", main_menu())
    for i, reply in enumerate(replies, 1):
        send(reply, main_menu() if i == len(replies) else None)
