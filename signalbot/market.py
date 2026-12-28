import time
from dataclasses import dataclass

from .http import get_json

URL = "https://data-api.binance.vision/api/v3/klines"


@dataclass(frozen=True)
class Candle:
    high: float
    low: float
    close: float
    close_time: int
    open: float = 0.0
    volume: float = 0.0


def fetch_candles(pair, timeframe, limit=300):
    """Return closed candles only, oldest first."""
    rows = get_json(URL, {"symbol": pair, "interval": timeframe, "limit": limit})
    now = time.time() * 1000
    return [Candle(float(r[2]), float(r[3]), float(r[4]), r[6], float(r[1]), float(r[5])) for r in rows if r[6] < now]
