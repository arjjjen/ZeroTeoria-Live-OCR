import unittest
from conditional_strategy import hint, parse_player, parse_dealer


class ConditionalTests(unittest.TestCase):
    def test_examples(self):
        for b, p, a in [
            ("10", "20", "STAI"),
            ("3", "15", "STAI"),
            ("4", "11", "RADDOPPIA"),
            ("10", "12", "PESCA"),
            ("9", "7/17", "PESCA"),
            ("6", "8/18", "RADDOPPIA"),
            ("1/11", "20", "STAI"),
            ("10", "15", "RESA"),
            ("10", "16", "PESCA"),
            ("6", "2/12", "DIVIDI"),
            ("10", "23", "SBALLATO"),
            ("10", "21", "21"),
        ]:
            with self.subTest(b=b, p=p):
                self.assertEqual(hint(b, p).action, a)

    def test_missing_and_invalid(self):
        for b, p, a in [
            ("—", "—", "IN ATTESA"),
            ("10", "—", "LETTURA PARZIALE"),
            ("20", "15", "NON DETERMINABILE"),
            ("4", "5/16", "NON DETERMINABILE"),
            ("1", "15", "NON DETERMINABILE"),
        ]:
            self.assertEqual(hint(b, p).action, a)

    def test_pairs_not_inferred(self):
        self.assertIn("Se 8+8", hint("10", "16").context)
        self.assertEqual(hint("10", "16").action, "PESCA")
        self.assertIn("coppia 9+9", hint("8", "18").context)

    def test_optional_fallbacks(self):
        self.assertIn("altrimenti PESCA", hint("4", "11").context)
        self.assertIn("altrimenti STAI", hint("6", "8/18").context)
        self.assertIn("Solo se ammessa", hint("10", "15").context)
