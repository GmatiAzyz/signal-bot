
from .commands import handle
from .config import TIMEFRAMES
from .market import fetch_candles
from .scanner import scan
from .strategy import STRATEGIES, STRATEGY_INFO, DEFAULT_STRATEGY


POPULAR = (
    "BTCUSDT", "ETHUSDT", "SOLUSDT",
    "BNBUSDT", "XRPUSDT", "DOGEUSDT",
)

COMMANDS = [
    {"command": "start", "description": "Open trading terminal"},
    {"command": "menu", "description": "Open main menu"},
    {"command": "scan", "description": "Scan your watchlist"},
    {"command": "list", "description": "Show monitored pairs"},
    {"command": "strategy", "description": "Choose signal strategy"},
]


# ─────────────────────────────────────────────
# UI COMPONENTS
# ─────────────────────────────────────────────

def keyboard(rows):
    return {
        "inline_keyboard": [
            [
                {"text": label, "callback_data": data}
                for label, data in row
            ]
            for row in rows
        ]
    }


def grid(buttons, width):
    return [
        buttons[i:i + width]
        for i in range(0, len(buttons), width)
    ]


def divider():
    return "━━━━━━━━━━━━━━━━━━━━"


def back_menu():
    return [("↩️  MAIN MENU", "ui:home")]


def footer():
    return "━━━━━━━━━━━━━━━━━━━━\n⚡ CRYPTO SIGNAL TERMINAL"


def show_result(title, message, state):
    return (
        f"{divider()}\n"
        f"{title}\n"
        f"{divider()}\n\n"
        f"{message}\n\n"
        f"{footer()}"
    )


# ─────────────────────────────────────────────
# HOME
# ─────────────────────────────────────────────

def home_text(state):
    strategy = getattr(state, "strategy", DEFAULT_STRATEGY)
    pairs = state.pairs

    pair_text = ", ".join(pairs[:4]) if pairs else "No pairs configured"

    if len(pairs) > 4:
        pair_text += f" +{len(pairs) - 4} more"

    return (
        f"{divider()}\n"
        "📊  CRYPTO SIGNAL TERMINAL\n"
        f"{divider()}\n\n"
        "Your personal market command center.\n\n"
        "┌  ACCOUNT OVERVIEW\n"
        f"│  🟢 Monitoring    {len(pairs)} pairs\n"
        f"│  ⏱ Timeframe      {state.timeframe}\n"
        f"│  🎯 Strategy       {strategy}\n"
        "└  WATCHLIST\n"
        f"   {pair_text}\n\n"
        "Select a section below."
    )


def main_menu():
    return keyboard([
        [("🔍  MARKET SCANNER", "ui:scan")],
        [
            ("📈  WATCHLIST", "ui:pairs"),
            ("🎯  STRATEGIES", "ui:strategy"),
        ],
        [
            ("⏱  TIMEFRAME", "ui:tf"),
            ("➕  ADD MARKET", "ui:add"),
        ],
        [
            ("➖  REMOVE MARKET", "ui:remove"),
            ("⚙️  SETTINGS", "ui:settings"),
        ],
        [("ℹ️  HELP & INFO", "ui:help")],
    ])


# ─────────────────────────────────────────────
# WATCHLIST
# ─────────────────────────────────────────────

def pairs_screen(state):
    rows = []

    if state.pairs:
        rows.extend(
            grid(
                [
                    (f"📈  {pair}", f"ui:pair:{pair}")
                    for pair in state.pairs
                ],
                2,
            )
        )
    else:
        rows.append([("📭  Watchlist is empty", "ui:noop")])

    rows.extend([
        [("➕  ADD MARKET", "ui:add")],
        [("🔍  SCAN WATCHLIST", "ui:scan")],
        back_menu(),
    ])

    text = (
        f"{divider()}\n"
        "📈  YOUR WATCHLIST\n"
        f"{divider()}\n\n"
        f"Monitoring {len(state.pairs)} market(s).\n\n"
        "Select a pair to view its options."
    )

    return text, keyboard(rows)


def pair_screen(pair):
    text = (
        f"{divider()}\n"
        f"📈  {pair}\n"
        f"{divider()}\n\n"
        "MARKET OPTIONS\n\n"
        "Choose what you want to do with this pair."
    )

    return text, keyboard([
        [("🔍  SCAN WATCHLIST", "ui:scan")],
        [("➖  REMOVE PAIR", f"ui:remove:{pair}")],
        [("↩️  WATCHLIST", "ui:pairs")],
        back_menu(),
    ])


# ─────────────────────────────────────────────
# ADD / REMOVE MARKET
# ─────────────────────────────────────────────

def add_screen():
    rows = grid(
        [
            (f"➕  {pair}", f"ui:add:{pair}")
            for pair in POPULAR
        ],
        2,
    )

    rows.extend([
        [("✍️  CUSTOM MARKET", "ui:custom")],
        back_menu(),
    ])

    text = (
        f"{divider()}\n"
        "➕  ADD MARKET\n"
        f"{divider()}\n\n"
        "Choose a popular market below.\n\n"
        "For another market, send its symbol directly:\n"
        "Example: ADAUSDT"
    )

    return text, keyboard(rows)


def remove_screen(state):
    rows = grid(
        [
            (f"➖  {pair}", f"ui:remove:{pair}")
            for pair in state.pairs
        ],
        2,
    )

    rows.append(back_menu())

    text = (
        f"{divider()}\n"
        "➖  REMOVE MARKET\n"
        f"{divider()}\n\n"
        "Select the market you want to remove."
        if state.pairs else
        f"{divider()}\n"
        "➖  REMOVE MARKET\n"
        f"{divider()}\n\n"
        "Your watchlist is currently empty."
    )

    return text, keyboard(rows)


# ─────────────────────────────────────────────
# TIMEFRAME
# ─────────────────────────────────────────────

def timeframe_screen(state):
    buttons = [
        (
            ("🟢  " if tf == state.timeframe else "⏱  ") + tf,
            f"ui:tf:{tf}",
        )
        for tf in TIMEFRAMES
    ]

    rows = grid(buttons, 3)
    rows.append(back_menu())

    text = (
        f"{divider()}\n"
        "⏱  TIMEFRAME SETTINGS\n"
        f"{divider()}\n\n"
        f"ACTIVE TIMEFRAME: {state.timeframe}\n\n"
        "Select your preferred chart interval."
    )

    return text, keyboard(rows)


# ─────────────────────────────────────────────
# STRATEGIES
# ─────────────────────────────────────────────

def strategy_screen(state):
    strategy = getattr(state, "strategy", DEFAULT_STRATEGY)

    buttons = []

    for name in STRATEGIES:
        label = (
            f"🟢  {name}"
            if name == strategy
            else f"🎯  {name}"
        )

        buttons.append((label, f"ui:strategy:{name}"))

    rows = grid(buttons, 2)
    rows.append(back_menu())

    description = STRATEGY_INFO.get(strategy, "No description available.")

    text = (
        f"{divider()}\n"
        "🎯  STRATEGY CENTER\n"
        f"{divider()}\n\n"
        f"ACTIVE STRATEGY\n"
        f"🟢  {strategy}\n\n"
        f"{description}\n\n"
        "Choose a strategy to activate it."
    )

    return text, keyboard(rows)


# ─────────────────────────────────────────────
# SETTINGS
# ─────────────────────────────────────────────

def settings_screen(state):
    strategy = getattr(state, "strategy", DEFAULT_STRATEGY)

    text = (
        f"{divider()}\n"
        "⚙️  TERMINAL SETTINGS\n"
        f"{divider()}\n\n"
        "CURRENT CONFIGURATION\n\n"
        f"📈  Markets: {len(state.pairs)}\n"
        f"⏱  Interval: {state.timeframe}\n"
        f"🎯  Strategy: {strategy}\n\n"
        "Choose a setting to modify."
    )

    return text, keyboard([
        [("📈  MANAGE MARKETS", "ui:pairs")],
        [("⏱  CHANGE TIMEFRAME", "ui:tf")],
        [("🎯  CHANGE STRATEGY", "ui:strategy")],
        back_menu(),
    ])


# ─────────────────────────────────────────────
# HELP
# ─────────────────────────────────────────────

def help_screen():
    text = (
        f"{divider()}\n"
        "ℹ️  HELP & INFORMATION\n"
        f"{divider()}\n\n"
        "🔍 MARKET SCANNER\n"
        "Scan your configured watchlist.\n\n"
        "📈 WATCHLIST\n"
        "View and manage your markets.\n\n"
        "🎯 STRATEGIES\n"
        "Choose the signal strategy.\n\n"
        "⏱ TIMEFRAME\n"
        "Change the chart interval.\n\n"
        "➕ ADD MARKET\n"
        "Add a supported trading pair.\n\n"
        "➖ REMOVE MARKET\n"
        "Remove a pair from your watchlist.\n\n"
        "You can also send a market symbol directly,\n"
        "for example BTCUSDT."
    )

    return text, keyboard([back_menu()])


# ─────────────────────────────────────────────
# MAIN ROUTER
# ─────────────────────────────────────────────

def respond(
    text,
    state,
    send,
    fetch=fetch_candles,
    photo=None,
    edit=None,
):
    """
    send(text, markup=None): send a new Telegram message.
    edit(text, markup=None): edit the current callback message.
    """

    text = text.strip()
    strategy = getattr(state, "strategy", DEFAULT_STRATEGY)

    def show(message, markup=None):
        if edit:
            return edit(message, markup)
        return send(message, markup)

    def command(command_text):
        replies = []

        handle(
            command_text,
            state,
            replies.append,
            fetch=fetch,
            photo=photo,
        )

        return replies

    # HOME
    if text.lower() in ("/start", "/menu", "/help", "ui:home"):
        return show(home_text(state), main_menu())

    # NO-OP
    if text == "ui:noop":
        return

    # WATCHLIST
    if text == "ui:pairs":
        message, markup = pairs_screen(state)
        return show(message, markup)

    if text.startswith("ui:pair:"):
        pair = text.split(":", 2)[2]
        message, markup = pair_screen(pair)
        return show(message, markup)

    # ADD MARKET
    if text == "ui:add":
        message, markup = add_screen()
        return show(message, markup)

    if text.startswith("ui:add:"):
        pair = text.split(":", 2)[2].upper().replace("/", "")

        replies = command(f"/add {pair}")

        message = "\n".join(replies) if replies else f"Added {pair}"

        return show(
            show_result("✅  MARKET UPDATED", message, state),
            main_menu(),
        )

    if text == "ui:custom":
        return show(
            "✍️  Send your market symbol in the chat.\n\n"
            "Example: ADAUSDT",
            keyboard([back_menu()]),
        )

    # REMOVE MARKET
    if text == "ui:remove":
        message, markup = remove_screen(state)
        return show(message, markup)

    if text.startswith("ui:remove:"):
        pair = text.split(":", 2)[2].upper()

        replies = command(f"/remove {pair}")
        message = "\n".join(replies) if replies else f"Removed {pair}"

        return show(
            show_result("✅  MARKET UPDATED", message, state),
            main_menu(),
        )

    # TIMEFRAME
    if text == "ui:tf":
        message, markup = timeframe_screen(state)
        return show(message, markup)

    if text.startswith("ui:tf:"):
        timeframe = text.split(":", 2)[2].lower()

        replies = command(f"/tf {timeframe}")
        message = "\n".join(replies) if replies else f"Timeframe set to {timeframe}"

        return show(
            show_result("⏱  TIMEFRAME UPDATED", message, state)
            + "\n\n"
            + home_text(state),
            main_menu(),
        )

    # STRATEGY
    if text == "ui:strategy":
        message, markup = strategy_screen(state)
        return show(message, markup)

    if text.startswith("ui:strategy:"):
        name = text.split(":", 2)[2].lower()

        replies = command(f"/strategy {name}")
        message = "\n".join(replies) if replies else f"Strategy set to {name}"

        return show(
            show_result("🎯  STRATEGY UPDATED", message, state)
            + "\n\n"
            + home_text(state),
            main_menu(),
        )

    # SETTINGS
    if text == "ui:settings":
        message, markup = settings_screen(state)
        return show(message, markup)

    # HELP
    if text == "ui:help":
        message, markup = help_screen()
        return show(message, markup)

    # SCAN
    if text == "ui:scan":
        if not state.pairs:
            return show(
                "📭  YOUR WATCHLIST IS EMPTY\n\n"
                "Add a market before starting a scan.",
                keyboard([
                    [("➕  ADD MARKET", "ui:add")],
                    back_menu(),
                ]),
            )

        show(
            f"{divider()}\n"
            "🔍  MARKET SCANNER\n"
            f"{divider()}\n\n"
            "⏳ Scanning your watchlist...\n"
            "Please wait.",
            keyboard([back_menu()]),
        )

        scan(
            state,
            send,
            manual=True,
            fetch=fetch,
            photo=photo,
        )

        return

    # DIRECT COMMANDS
    if not text.startswith("/"):
        text = "/add " + text

    replies = command(text)

    if text == "/scan" and not replies:
        return show(
            "✅  SCAN COMPLETE",
            main_menu(),
        )

    if not replies:
        return

    for index, reply in enumerate(replies):
        markup = main_menu() if index == len(replies) - 1 else None

        if edit and index == 0:
            show(reply, markup)
        else:
            send(reply, markup)

