#!/usr/bin/env python3
"""Unit test Knight's Tour. Jalankan: python -m unittest test_knights_tour -v"""

import io
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout

from knights_tour import find_tour, is_valid_tour, main, parse_square, tour_to_svg


class TestKnightsTour(unittest.TestCase):
    def test_every_start_8x8(self):
        for closed in (False, True):
            for r in range(8):
                for c in range(8):
                    path = find_tour(8, (r, c), closed)
                    self.assertIsNotNone(path, (r, c, closed))
                    self.assertEqual(path[0], (r, c))
                    self.assertTrue(is_valid_tour(path, 8, closed))

    def test_odd_board_rules(self):
        self.assertIsNone(find_tour(5, (0, 0), closed=True))  # cycle mustahil, kotak ganjil
        self.assertIsNone(find_tour(5, (0, 1), closed=False))  # mulai dari warna minoritas
        self.assertTrue(is_valid_tour(find_tour(5, (0, 0), closed=False), 5, False))

    def test_no_tour_on_small_boards(self):
        for n in (2, 3, 4):
            self.assertIsNone(find_tour(n, (0, 0), closed=False))

    def test_validator_rejects_bad_tour(self):
        path = find_tour(8, (0, 0), closed=False)
        self.assertFalse(is_valid_tour(path[:-1], 8, False))
        self.assertFalse(is_valid_tour([path[0], path[2]] + path[1:2] + path[3:], 8, False))

    def test_parse_square(self):
        self.assertEqual(parse_square("a1", 8), (0, 0))
        self.assertEqual(parse_square("H8", 8), (7, 7))
        for bad in ("i1", "a9", "1a", ""):
            with self.assertRaises(ValueError):
                parse_square(bad, 8)

    def test_svg_and_cli(self):
        ET.fromstring(tour_to_svg(find_tour(8, (0, 0), True), 8, True))
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["--start", "d4", "--closed"]), 0)
        self.assertIn("Valid: YA", out.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
