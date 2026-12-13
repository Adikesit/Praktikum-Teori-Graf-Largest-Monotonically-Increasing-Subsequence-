#!/usr/bin/env python3
"""
Unit Test Komprehensif untuk LMIS Solver
Menguji:
1. Contoh resmi Slide 3 (TG 02 Tree): 4, 1, 13, 7, 0, 2, 8, 11, 3
2. Properti dan teorema graf pohon (Teorema 2-1, Teorema 2-2, Teorema 2-5)
3. Edge cases: kosong, 1 elemen, duplikat (strict vs non-decreasing), negatif, desimal, menurun, menaik
4. Cross-validation acak antara Tree Search, DP O(n^2), dan Binary Search O(n log n)
5. Skalabilitas pada input besar (n = 2000)
6. Parser, import CSV/TXT, export TXT/JSON/CSV/SVG, dan HTTP API server
"""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen

from lmis_engine import (
    compare_algorithms,
    export_result,
    generate_random_sequence,
    load_sequence_from_file,
    parse_sequence,
    render_ascii_tree,
    solve_binary_search,
    solve_dp,
    solve_tree,
)
from server import create_server


class TestLMISSlide3AndTheorems(unittest.TestCase):
    SLIDE3_SEQ = [4, 1, 13, 7, 0, 2, 8, 11, 3]
    EXPECTED_SUBSEQS = [
        [4, 7, 8, 11],
        [1, 7, 8, 11],
        [1, 2, 8, 11],
        [0, 2, 8, 11],
    ]

    def test_slide3_tree_exact(self) -> None:
        res = solve_tree(self.SLIDE3_SEQ, strict=True)
        self.assertEqual(res.length, 4)
        self.assertEqual(res.total_optimal_count, 4)
        self.assertEqual(res.subsequences, self.EXPECTED_SUBSEQS)
        self.assertIsNotNone(res.tree_metrics)
        m = res.tree_metrics
        assert m is not None
        self.assertTrue(m.theorem_2_1_unique_path)
        self.assertTrue(m.theorem_2_2_edge_formula)
        self.assertEqual(m.edge_count, m.vertex_count - 1)
        self.assertEqual(m.max_level, 4)
        self.assertEqual(m.root_eccentricity, 4)
        self.assertFalse(m.truncated)

    def test_slide3_dp_and_bs_match_tree(self) -> None:
        comp = compare_algorithms(self.SLIDE3_SEQ, strict=True)
        self.assertTrue(comp["consistent"])
        self.assertEqual(comp["results"]["dp"].subsequences, self.EXPECTED_SUBSEQS)
        self.assertEqual(comp["results"]["binary_search"].length, 4)
        bs_sub = comp["results"]["binary_search"].subsequences[0]
        self.assertIn(bs_sub, self.EXPECTED_SUBSEQS)

    def test_ascii_tree_render(self) -> None:
        res = solve_tree(self.SLIDE3_SEQ, strict=True)
        assert res.tree_root is not None
        rendered = render_ascii_tree(res.tree_root)
        self.assertIn("[ROOT]", rendered)
        self.assertIn("★", rendered)


class TestLMISEdgeCases(unittest.TestCase):
    def test_empty_sequence(self) -> None:
        for fn in (solve_tree, solve_dp, solve_binary_search):
            res = fn([], strict=True)
            self.assertEqual(res.length, 0)
            self.assertEqual(res.subsequences, [])

    def test_single_element(self) -> None:
        for fn in (solve_tree, solve_dp, solve_binary_search):
            res = fn([42], strict=True)
            self.assertEqual(res.length, 1)
            self.assertEqual(res.subsequences, [[42]])
        res_tree = solve_tree([42], strict=True)
        assert res_tree.tree_metrics is not None
        self.assertEqual(res_tree.tree_metrics.vertex_count, 2)
        self.assertEqual(res_tree.tree_metrics.edge_count, 1)
        self.assertTrue(res_tree.tree_metrics.theorem_2_2_edge_formula)

    def test_all_equal_strict_vs_non_decreasing(self) -> None:
        seq = [5, 5, 5, 5]
        res_strict = solve_tree(seq, strict=True)
        self.assertEqual(res_strict.length, 1)
        self.assertEqual(res_strict.total_optimal_count, 4)

        res_nondec = solve_tree(seq, strict=False)
        self.assertEqual(res_nondec.length, 4)
        self.assertEqual(res_nondec.subsequences, [[5, 5, 5, 5]])

    def test_strictly_decreasing(self) -> None:
        seq = [10, 8, 6, 4, 2]
        comp = compare_algorithms(seq, strict=True)
        self.assertTrue(comp["consistent"])
        self.assertEqual(comp["results"]["tree"].length, 1)
        self.assertEqual(comp["results"]["tree"].total_optimal_count, 5)

    def test_strictly_increasing_power_of_two_nodes(self) -> None:
        seq = [1, 2, 3, 4, 5]
        res = solve_tree(seq, strict=True)
        self.assertEqual(res.length, 5)
        self.assertEqual(res.subsequences, [[1, 2, 3, 4, 5]])
        assert res.tree_metrics is not None
        # Total simpul untuk urutan menaik sepanjang n = 2^n (termasuk dummy root)
        self.assertEqual(res.tree_metrics.vertex_count, 2 ** len(seq))
        self.assertEqual(res.tree_metrics.edge_count, 2 ** len(seq) - 1)

    def test_negative_and_float_numbers(self) -> None:
        seq = [-3.5, -1.2, -2.0, 0, 2.5, 1.1, 4.75]
        comp = compare_algorithms(seq, strict=True)
        self.assertTrue(comp["consistent"])
        self.assertEqual(comp["results"]["dp"].length, 5)
        self.assertIn([-3.5, -1.2, 0, 2.5, 4.75], comp["results"]["dp"].subsequences)

    def test_randomized_cross_validation(self) -> None:
        for seed in range(40):
            seq = generate_random_sequence(length=10, low=-5, high=10, seed=seed)
            for strict in (True, False):
                comp = compare_algorithms(seq, strict=strict, max_tree_nodes=50000)
                self.assertTrue(
                    comp["consistent"],
                    f"Tidak konsisten pada seed={seed}, strict={strict}, seq={seq}",
                )

    def test_large_scale_binary_search_and_dp(self) -> None:
        seq = generate_random_sequence(length=1500, low=0, high=500, seed=123)
        res_bs = solve_binary_search(seq, strict=True)
        self.assertGreater(res_bs.length, 20)
        # Pastikan hasil benar-benar strictly increasing & subsequence valid
        sub = res_bs.subsequences[0]
        idxs = res_bs.subsequence_indices[0]
        self.assertTrue(all(sub[i] < sub[i + 1] for i in range(len(sub) - 1)))
        self.assertTrue(all(idxs[i] < idxs[i + 1] for i in range(len(idxs) - 1)))
        self.assertEqual([seq[i] for i in idxs], sub)

        # Validasi terhadap DP pada n=250
        seq_med = seq[:250]
        self.assertEqual(
            solve_dp(seq_med, strict=True).length,
            solve_binary_search(seq_med, strict=True).length,
        )


class TestIOAndServer(unittest.TestCase):
    def test_parse_flexible_formats(self) -> None:
        self.assertEqual(parse_sequence("[4, 1, 13; 7 0\n2, 8, 11, 3]"), [4, 1, 13, 7, 0, 2, 8, 11, 3])
        self.assertEqual(parse_sequence("-1.5, 2, 3.25"), [-1.5, 2, 3.25])
        with self.assertRaises(ValueError):
            parse_sequence("1, 2, abc, 4")

    def test_file_import_and_exports(self) -> None:
        sample_csv = Path(__file__).resolve().parent / "sample_data.csv"
        loaded = load_sequence_from_file(sample_csv)
        self.assertEqual(loaded, [4, 1, 13, 7, 0, 2, 8, 11, 3])

        res = solve_tree(loaded, strict=True)
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            for ext in (".txt", ".json", ".csv", ".svg"):
                out = export_result(res, tmp / f"out{ext}")
                self.assertTrue(out.exists())
                self.assertGreater(out.stat().st_size, 50)
            svg_text = (tmp / "out.svg").read_text(encoding="utf-8")
            self.assertIn("<svg", svg_text)
            json_data = json.loads((tmp / "out.json").read_text(encoding="utf-8"))
            self.assertEqual(json_data["length"], 4)

    def test_http_server_endpoints(self) -> None:
        httpd = create_server("127.0.0.1", 0)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            with urlopen(f"http://127.0.0.1:{port}/api/health") as resp:
                health = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(health["status"], "ok")

            req = Request(
                f"http://127.0.0.1:{port}/api/solve",
                data=json.dumps({"sequence": "4, 1, 13, 7, 0, 2, 8, 11, 3", "strict": True}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(req) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(data["length"], 4)
                self.assertEqual(data["total_optimal_count"], 4)
                self.assertTrue(data["consistent"])
                self.assertTrue(data["tree_metrics"]["theorem_2_2_edge_formula"])
        finally:
            httpd.shutdown()
            httpd.server_close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
