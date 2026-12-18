import unittest
from strategy_lab import Demo, FIXTURES
from live_app import transcription_state


class BroadcastTests(unittest.TestCase):
    def test_synthetic_cases(self):
        d = Demo()
        while d.step() is not None:
            pass
        self.assertEqual(d.report()["passed"], len(FIXTURES))
        self.assertEqual(d.report()["scope"], "synthetic_initial_hands_only")

    def test_transcription_states(self):
        self.assertEqual(transcription_state(("—", "—")), "IN ATTESA")
        self.assertEqual(transcription_state(("10", "—")), "LETTURA PARZIALE")
        self.assertEqual(transcription_state(("10", "12")), "TRASCRIZIONE")
