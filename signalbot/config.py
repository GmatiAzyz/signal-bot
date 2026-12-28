import os
from dataclasses import dataclass

TIMEFRAMES = ("5m", "15m", "1h", "4h", "1d")


@dataclass(frozen=True)
class Config:
    token: str
    chat_id: str
    state_file: str = "state.json"
    scan_every: int = 60


def load_env(path=".env"):
    """Read KEY=value lines into the environment (existing values win)."""
    if not os.path.exists(path):
        return
    with open(path) as f:
        for line in f:
            key, sep, value = line.strip().partition("=")
            if sep and not key.startswith("#"):
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def load_config():
    load_env()
    token = os.environ.get("BOT_TOKEN", "")
    if not token:
        raise SystemExit("BOT_TOKEN is missing. Copy .env.example to .env and fill it in.")
    return Config(token=token, chat_id=os.environ.get("CHAT_ID", ""))
