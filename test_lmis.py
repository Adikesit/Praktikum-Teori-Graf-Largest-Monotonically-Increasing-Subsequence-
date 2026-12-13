#!/usr/bin/env python3
"""Unit test LMIS Solver. Jalankan: python -m unittest test_lmis -v"""

from __future__ import annotations

import io
import json
import random
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import cli
from lmis_engine import (
    compare_algorithms,
    export_result,
    is_increasing,
    load_sequence_from_file,
    parse_sequence,
    render_ascii_tree,
    solve_binary_search,
    solve_dp,
    solve_tree,
)

EXAMPLE = [4, 1, 13, 7, 0, 2, 8, 11, 3]
EXAMPLE_SOLUTIONS = [[0, 3, 6, 7], [1, 3, 6, 7], [1, 5, 6, 7], [4, 5, 6, 7]]


def brute_force(sequence, strict):
    """Coba semua 2^n subsequence; dipakai sebagai kunci jawaban."""
    n = len(sequence)
    best, solutions = 0, []
    for mask in range(1, 1 << n):
        idx = [i for i in range(n) if mask >> i & 1]
        if all(is_increasing(sequence[a], sequence[b], strict) for a, b in zip(idx, idx[1:])):
            if len(idx) > best:
                best, solutions = len(idx), [idx]
            elif len(idx) == best:
                solutions.append(idx)
    return best, sorted(solutions)


class TestAlgorithms(unittest.TestCase):
    def test_example(self):
        for solver in (solve_tree, solve_dp):
            res = solver(EXAMPLE, True)
            self.assertEqual(res.length, 4)
            self.assertEqual(res.solutions, EXAMPLE_SOLUTIONS)
        self.assertIn(solve_binary_search(EXAMPLE, True).solutions[0], EXAMPLE_SOLUTIONS)

    def test_tree_metrics(self):
        m = solve_tree(EXAMPLE, True).metrics
        self.assertTrue(m["edges_is_v_minus_1"])
        self.assertEqual(m["height"], 4)
        self.assertEqual(m["pendant"], m["leaves"])  # root berderajat > 1

    def test_increasing_tree_has_2_pow_n_vertices(self):
        self.assertEqual(solve_tree([1, 2, 3, 4, 5], True).metrics["vertices"], 2**5)

    def test_empty_and_single(self):
        for solver in (solve_tree, solve_dp, solve_binary_search):
            self.assertEqual(solver([], True).length, 0)
            self.assertEqual(solver([42], True).solutions, [[0]])

    def test_strict_vs_non_decreasing(self):
        self.assertEqual(solve_tree([5, 5, 5, 5], True).total_solutions, 4)
        self.assertEqual(solve_tree([5, 5, 5, 5], False).solutions, [[0, 1, 2, 3]])

    def test_against_brute_force(self):
        for seed in range(200):
            rng = random.Random(seed)
            seq = [rng.randint(-3, 6) for _ in range(rng.randint(1, 10))]
            for strict in (True, False):
                best, solutions = brute_force(seq, strict)
                self.assertEqual(solve_tree(seq, strict).solutions, solutions, seq)
                self.assertEqual(solve_dp(seq, strict).solutions, solutions, seq)
                self.assertEqual(solve_dp(seq, strict).total_solutions, len(solutions), seq)
                self.assertEqual(solve_binary_search(seq, strict).length, best, seq)
                self.assertTrue(compare_algorithms(seq, strict)["consistent"])

    def test_long_input_does_not_crash(self):
        seq = list(range(3000))
        comparison = compare_algorithms(seq, True)
        self.assertEqual(comparison["results"][1].length, 3000)
        self.assertTrue(comparison["results"][0].incomplete)

    def test_ascii_tree(self):
        text = render_ascii_tree(solve_tree(EXAMPLE, True).tree)
        self.assertIn("[ROOT]", text)
        self.assertIn("★", text)


class TestInputOutput(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_sequence("[4, 1, 13; 7 0\n2]"), [4, 1, 13, 7, 0, 2])
        self.assertEqual(parse_sequence("-1.5, 2, 1e3"), [-1.5, 2, 1000.0])
        for bad in ("1, abc", "1_000", "nan", "1e400"):
            with self.assertRaises(ValueError):
                parse_sequence(bad)

    def test_file_and_export(self):
        sample = Path(__file__).resolve().parent / "sample_data.csv"
        self.assertEqual(load_sequence_from_file(sample), EXAMPLE)
        res = solve_tree(EXAMPLE, True)
        with tempfile.TemporaryDirectory() as tmp:
            for ext in (".txt", ".json", ".csv"):
                self.assertGreater(export_result(res, Path(tmp) / f"out{ext}").stat().st_size, 20)
            data = json.loads((Path(tmp) / "out.json").read_text(encoding="utf-8"))
            self.assertEqual(data["length"], 4)

    def test_cli_runs(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main(["--input", "4 1 13 7 0 2 8 11 3", "--ascii", "--compare"])
        self.assertEqual(code, 0)
        self.assertIn("KONSISTEN", out.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
