import os
import tempfile
import unittest

from signalbot.commands import handle
from signalbot.indicators import ema, rsi, sma, bollinger, stochastic, adx, supertrend, macd
from signalbot.market import Candle
from signalbot.storage import State
from signalbot.strategy import (
    run_strategy, list_strategies, STRATEGIES, strategy_ema_cross
)


def flat_candles(n=100):
    return [Candle(101, 99, 100, i, open=100, volume=10) for i in range(n)]


def trending_up(n=100):
    """Simple rising closes."""
    return [Candle(100 + i * 0.5 + 1, 100 + i * 0.5 - 1, 100 + i * 0.5, i,
                   open=100 + i * 0.5 - 0.2, volume=10 + i) for i in range(n)]


class BotTests(unittest.TestCase):
    def test_indicators(self):
        self.assertEqual(ema([5, 5, 5], 20)[-1], 5)
        self.assertEqual(rsi(list(range(1, 40))), 100)
        self.assertAlmostEqual(sma([1, 2, 3, 4, 5], 3)[-1], 4.0)
        mid, up, lo = bollinger([1, 2, 3, 4, 5, 6, 7, 8, 9, 10] * 3, 5)
        self.assertIsNotNone(mid[-1])
        self.assertGreater(up[-1], mid[-1])
        self.assertLess(lo[-1], mid[-1])

    def test_stochastic(self):
        candles = flat_candles(30)
        k, d = stochastic(candles)
        self.assertIsNotNone(k[-1])
        self.assertIsNotNone(d[-1])

    def test_adx_supertrend(self):
        candles = trending_up(60)
        adx_s, pdi, mdi = adx(candles)
        self.assertIsNotNone(adx_s[-1])
        st, direction = supertrend(candles)
        self.assertIsNotNone(st[-1])
        self.assertIn(direction[-1], (1, -1))

    def test_macd(self):
        closes = [c.close for c in trending_up(60)]
        m, s, h = macd(closes)
        self.assertEqual(len(m), len(closes))

    def test_ema_cross_flat_no_signal(self):
        result = strategy_ema_cross(flat_candles())
        self.assertIsNone(result.side)

    def test_all_strategies_run(self):
        candles = trending_up(250)  # score strategy needs ~200
        for name in list_strategies():
            result = run_strategy(name, candles, candles)
            self.assertIsNotNone(result.price)
            self.assertEqual(result.name, name)

    def test_strategy_command(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "state.json")
            state = State(path)
            sent = []
            handle("/strategy bollinger", state, sent.append, fetch=lambda *a: [])
            self.assertEqual(State(path).strategy, "bollinger")
            self.assertTrue(any("bollinger" in s for s in sent))

    def test_add_is_saved(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "state.json")
            sent = []
            handle("/add btc/usdt", State(path), sent.append, fetch=lambda *a: [])
            self.assertEqual(State(path).pairs, ["BTCUSDT"])
            self.assertEqual(sent, ["Added BTCUSDT"])


if __name__ == "__main__":
    unittest.main()
