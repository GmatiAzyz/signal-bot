# Signal Bot

A lightweight Telegram bot that scans crypto pairs on Binance and sends trading signals. Built in Python, it pulls free historical data, runs multiple technical‑analysis strategies, and delivers results directly to a chat.

## Features
- **Real‑time scanning** of Binance symbols using the public API.
- **Multiple strategies** – score‑based, EMA crossover, Bollinger bands, Supertrend, Stochastic‑RSI, MACD, etc.
- **Telegram commands** to add/remove pairs, list, change timeframe, trigger a scan, and switch strategies.
- **Persisted state** – the bot remembers your pairs, strategy and timeframe between restarts.
- **Optional chart generation** using matplotlib (if installed).
- **No external dependencies** – everything runs with the standard library, except optional `matplotlib` for charts.

## Getting Started

### Prerequisites
- Python 3.8 or newer
- (Optional) `matplotlib` if you want PNG charts sent by the bot.

### Installation
```bash
# Clone the repo
git clone https://github.com/your-username/signal-bot.git
cd signal-bot

# Optional: create a venv
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install optional dependencies
pip install -U matplotlib
```

### Configuration
Create a bot via [BotFather](https://t.me/BotFather) and copy the token.
```bash
cp .env.example .env
# Edit .env
vim .env
```

Fill in the following variables:
```
BOT_TOKEN=YOUR_TELEGRAM_BOT_TOKEN
CHAT_ID=YOUR_TELEGRAM_CHAT_ID
```

The bot writes the chat id automatically the first time it starts. To get it, run the bot and send any message to it – it will log the chat id.

### Running the bot
```bash
./run.sh
```

The bot will start, scan the default list of pairs (BTCUSDT, ETHUSDT, etc.), and answer to commands.

### Commands
```
/add <symbol>          – Add a Binance symbol to monitor
/remove <symbol>       – Stop monitoring a symbol
/list                  – Show the monitored list
/tf <timeframe>        – Change the chart timeframe (e.g., 1m, 5m, 1h)
/scan                  – Force a scan now
/strategy <name>       – Show or switch the current strategy
/menu                  – Show an inline menu for common actions
```

### Strategies
Choose a strategy with `/strategy <name>` or via the inline menu. Available strategies:

| Name         | Description |
|--------------|-------------|
| `score`      | Multi‑factor score (default). Considers EMA trend, higher TF, MACD, RSI, volume, and support/resistance.
| `ema_cross`  | Classic EMA 20/50 crossover with RSI filter.
| `bollinger`  | Mean‑reversion at Bollinger bands with RSI extremes.
| `supertrend` | Supertrend flip filtered by ADX strength.
| `stoch_rsi`  | Stochastic cross in oversold/overbought zones + RSI.
| `macd`       | MACD/Signal crossover with histogram confirmation.

### Indicators
All common technical indicators are implemented in `signalbot/indicators.py` and include:
- EMA, SMA, RSI, ATR
- Bollinger Bands, Stochastic, MACD
- ADX, Supertrend

### Testing
```bash
python -m unittest -v
```

## Contributing
Feel free to open issues or pull requests. Please follow PEP‑8 style guidelines and keep the tests passing.

## License
MIT © 2024 Signal Bot
