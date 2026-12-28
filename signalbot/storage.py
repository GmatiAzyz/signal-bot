import json
import os

from .strategy import DEFAULT_STRATEGY


class State:
    def __init__(self, path):
        self.path = path
        self.pairs, self.timeframe, self.sent = [], "1h", {}
        self.strategy = DEFAULT_STRATEGY
        if os.path.exists(path):
            with open(path) as f:
                data = json.load(f)
            self.pairs = data.get("pairs", [])
            self.timeframe = data.get("tf", "1h")
            self.sent = data.get("sent", {})
            self.strategy = data.get("strategy", DEFAULT_STRATEGY)

    def save(self):
        temp = self.path + ".tmp"
        with open(temp, "w") as f:
            json.dump({
                "pairs": self.pairs,
                "tf": self.timeframe,
                "sent": self.sent,
                "strategy": self.strategy,
            }, f)
        os.replace(temp, self.path)
