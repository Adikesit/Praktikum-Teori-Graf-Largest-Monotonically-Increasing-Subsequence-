"""
LMIS (Largest Monotonically Increasing Subsequence) Solver
Tugas Praktikum 1 - Teori Graph (EF234304), materi TG 02 Tree.

Ide utama (Tree-Based Search):
  1. Buat dummy root di level 0.
  2. Anak root = semua elemen a[0], a[1], ..., a[n-1].
  3. Anak dari simpul a[i] = semua a[j] dengan j > i dan a[i] < a[j]
     (a[i] <= a[j] untuk mode non-decreasing).
  4. Setiap lintasan root -> simpul adalah subsequence yang naik,
     jadi LMIS = lintasan terpanjang = height pohon.

DP O(n^2) dan Binary Search O(n log n) dipakai sebagai pembanding
untuk memastikan jawaban Tree-Based Search benar.
"""

from __future__ import annotations

import bisect
import csv
import json
import math
import random
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Union

Number = Union[int, float]

# Pembangunan pohon dan backtracking DP bersifat rekursif sedalam panjang input;
# batas bawaan Python (1000) membuat input panjang crash.
sys.setrecursionlimit(20000)


def is_increasing(a: Number, b: Number, strict: bool) -> bool:
    return a < b if strict else a <= b


def format_number(x: Number) -> str:
    if isinstance(x, float):
        return str(int(x)) if x.is_integer() else f"{x:g}"
    return str(x)


def mode_name(strict: bool) -> str:
    return "Strictly Increasing (<)" if strict else "Non-Decreasing (<=)"


# =============================================================================
# 1. INPUT
# =============================================================================

NUMBER_PATTERN = re.compile(r"[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?")
INTEGER_PATTERN = re.compile(r"[+-]?\d+")


def parse_sequence(text: str) -> List[Number]:
    """Ubah teks seperti "4, 1, 13 7; [0 2]" menjadi list bilangan."""
    numbers: List[Number] = []
    for token in re.split(r"[\s,;\[\]()]+", text):
        if not token:
            continue
        if not NUMBER_PATTERN.fullmatch(token):
            raise ValueError(f"Bukan bilangan: '{token}'")
        value = int(token) if INTEGER_PATTERN.fullmatch(token) else float(token)
        if not math.isfinite(value):
            raise ValueError(f"Bilangan terlalu besar: '{token}'")
        numbers.append(value)
    return numbers


def load_sequence_from_file(path: Union[str, Path]) -> List[Number]:
    """Baca bilangan dari file .txt/.csv. Baris '#' diabaikan, baris pertama boleh header."""
    numbers: List[Number] = []
    lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    for line_no, line in enumerate(lines, 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            numbers.extend(parse_sequence(line))
        except ValueError as err:
            if line_no == 1:
                continue
            raise ValueError(f"Baris {line_no}: {err}") from None
    return numbers


def generate_random_sequence(
    length: int, low: int = 0, high: int = 20, seed: Optional[int] = None
) -> List[int]:
    if length < 0:
        raise ValueError("Panjang urutan tidak boleh negatif.")
    if low > high:
        raise ValueError("Nilai minimum tidak boleh lebih besar dari maksimum.")
    rng = random.Random(seed)
    return [rng.randint(low, high) for _ in range(length)]


# =============================================================================
# 2. HASIL
# =============================================================================


@dataclass
class TreeNode:
    index: int  # posisi elemen di urutan, -1 untuk root
    value: Optional[Number]  # None untuk root
    level: int
    children: List["TreeNode"] = field(default_factory=list)
    on_lmis: bool = False  # True jika simpul ini dilewati salah satu LMIS

    def label(self) -> str:
        return "ROOT" if self.value is None else format_number(self.value)


@dataclass
class LMISResult:
    algorithm: str
    sequence: List[Number]
    strict: bool
    length: int
    solutions: List[List[int]]  # tiap solusi = daftar indeks elemen
    total_solutions: int
    elapsed_ms: float
    incomplete: bool = False  # True jika pohon/daftar solusi dipotong karena terlalu besar
    notes: List[str] = field(default_factory=list)
    tree: Optional[TreeNode] = None
    metrics: Optional[dict] = None
    dp_table: Optional[List[dict]] = None

    def values(self, solution: List[int]) -> List[Number]:
        return [self.sequence[i] for i in solution]


def elapsed_since(start: float) -> float:
    return (time.perf_counter() - start) * 1000.0


# =============================================================================
# 3. ALGORITMA 1: TREE-BASED SEARCH (TG 02 Tree)
# =============================================================================


def build_tree(sequence: List[Number], strict: bool, max_nodes: int):
    """Bangun pohon LMIS. Berhenti jika jumlah simpul mencapai max_nodes."""
    root = TreeNode(index=-1, value=None, level=0)
    node_count = 1
    truncated = False

    def add_children(parent: TreeNode, start: int) -> None:
        nonlocal node_count, truncated
        for j in range(start, len(sequence)):
            if parent.value is not None and not is_increasing(parent.value, sequence[j], strict):
                continue
            if node_count >= max_nodes:
                truncated = True
                return
            child = TreeNode(index=j, value=sequence[j], level=parent.level + 1)
            parent.children.append(child)
            node_count += 1
            add_children(child, j + 1)
            if truncated:
                return

    add_children(root, 0)
    return root, truncated


def all_nodes(root: TreeNode) -> List[TreeNode]:
    nodes, stack = [], [root]
    while stack:
        node = stack.pop()
        nodes.append(node)
        stack.extend(node.children)
    return nodes


def tree_metrics(root: TreeNode) -> dict:
    """Properti tree: v, e (Teorema 2-2: e = v - 1), height, leaf, pendant, cut vertex (Teorema 2-5)."""
    nodes = all_nodes(root)
    edges = sum(len(node.children) for node in nodes)
    # derajat = jumlah anak + 1 edge ke parent (root tidak punya parent)
    degrees = [len(node.children) + (0 if node is root else 1) for node in nodes]
    return {
        "vertices": len(nodes),
        "edges": edges,
        "edges_is_v_minus_1": edges == len(nodes) - 1,
        "height": max(node.level for node in nodes),
        "leaves": sum(1 for node in nodes if not node.children),
        "pendant": degrees.count(1),
        "cut_vertices": sum(1 for d in degrees if d > 1),
    }


def solve_tree(sequence: List[Number], strict: bool = True, max_nodes: int = 10000) -> LMISResult:
    start = time.perf_counter()
    sequence = list(sequence)
    root, truncated = build_tree(sequence, strict, max_nodes)
    metrics = tree_metrics(root)
    height = metrics["height"]

    # Cari semua lintasan root -> simpul di level = height, tandai simpulnya.
    solutions: List[List[int]] = []

    def collect(node: TreeNode, path: List[int]) -> bool:
        if node.level == height and height > 0:
            solutions.append(path.copy())
            node.on_lmis = True
            return True
        for child in node.children:
            path.append(child.index)
            if collect(child, path):
                node.on_lmis = True
            path.pop()
        return node.on_lmis

    collect(root, [])

    notes = []
    if truncated:
        notes.append(
            f"Pohon dipotong pada {max_nodes} simpul (ukuran pohon bisa 2^n). "
            "Gunakan DP atau Binary Search untuk input panjang."
        )
    return LMISResult(
        algorithm="Tree-Based Search",
        sequence=sequence,
        strict=strict,
        length=height,
        solutions=solutions,
        total_solutions=len(solutions),
        elapsed_ms=elapsed_since(start),
        incomplete=truncated,
        notes=notes,
        tree=root,
        metrics=metrics,
    )


# =============================================================================
# 4. ALGORITMA 2: DYNAMIC PROGRAMMING O(n^2)
# =============================================================================


def solve_dp(sequence: List[Number], strict: bool = True, max_solutions: int = 500) -> LMISResult:
    """
    length[i] = panjang LMIS terpanjang yang berakhir di indeks i
    count[i]  = banyaknya LMIS dengan panjang length[i] yang berakhir di i
    prev[i]   = indeks j sebelum i pada LMIS tersebut
    """
    start = time.perf_counter()
    sequence = list(sequence)
    n = len(sequence)
    length = [1] * n
    count = [1] * n
    prev: List[List[int]] = [[] for _ in range(n)]

    for i in range(n):
        for j in range(i):
            if not is_increasing(sequence[j], sequence[i], strict):
                continue
            if length[j] + 1 > length[i]:
                length[i] = length[j] + 1
                count[i] = count[j]
                prev[i] = [j]
            elif length[j] + 1 == length[i]:
                count[i] += count[j]
                prev[i].append(j)

    best = max(length, default=0)
    ends = [i for i in range(n) if length[i] == best]
    total = sum(count[i] for i in ends)

    # Telusuri balik lewat prev[] untuk mendapatkan solusinya.
    solutions: List[List[int]] = []

    def backtrack(i: int, reversed_path: List[int]) -> None:
        if len(solutions) >= max_solutions:
            return
        reversed_path.append(i)
        if not prev[i]:
            solutions.append(reversed_path[::-1])
        for j in prev[i]:
            backtrack(j, reversed_path)
        reversed_path.pop()

    for end in ends:
        backtrack(end, [])
    solutions.sort()  # urutan kiri-ke-kanan, sama dengan urutan DFS pada pohon

    notes = []
    if total > len(solutions):
        notes.append(f"Ada {total} LMIS; hanya {len(solutions)} yang ditampilkan.")
    dp_table = [
        {"index": i, "value": sequence[i], "length": length[i], "prev": prev[i], "count": count[i]}
        for i in range(n)
    ]
    return LMISResult(
        algorithm="Dynamic Programming",
        sequence=sequence,
        strict=strict,
        length=best,
        solutions=solutions,
        total_solutions=total,
        elapsed_ms=elapsed_since(start),
        incomplete=total > len(solutions),
        notes=notes,
        dp_table=dp_table,
    )


# =============================================================================
# 5. ALGORITMA 3: BINARY SEARCH O(n log n)
# =============================================================================


def solve_binary_search(sequence: List[Number], strict: bool = True) -> LMISResult:
    """
    tails[k] = nilai akhir terkecil dari subsequence naik dengan panjang k+1.
    Setiap elemen menggantikan posisi hasil binary search di tails.
    Hanya menghasilkan satu LMIS.
    """
    start = time.perf_counter()
    sequence = list(sequence)
    tails: List[Number] = []
    tails_index: List[int] = []
    prev = [-1] * len(sequence)

    for i, value in enumerate(sequence):
        pos = bisect.bisect_left(tails, value) if strict else bisect.bisect_right(tails, value)
        if pos == len(tails):
            tails.append(value)
            tails_index.append(i)
        else:
            tails[pos] = value
            tails_index[pos] = i
        if pos > 0:
            prev[i] = tails_index[pos - 1]

    solution: List[int] = []
    i = tails_index[-1] if tails_index else -1
    while i != -1:
        solution.append(i)
        i = prev[i]
    solution.reverse()

    return LMISResult(
        algorithm="Binary Search",
        sequence=sequence,
        strict=strict,
        length=len(solution),
        solutions=[solution] if solution else [],
        total_solutions=1 if solution else 0,
        elapsed_ms=elapsed_since(start),
        notes=["Binary Search hanya mencari satu LMIS."],
    )


def compare_algorithms(sequence: List[Number], strict: bool = True, max_tree_nodes: int = 10000) -> dict:
    """Jalankan ketiga algoritma dan periksa apakah hasilnya sama."""
    tree = solve_tree(sequence, strict, max_tree_nodes)
    dp = solve_dp(sequence, strict)
    bs = solve_binary_search(sequence, strict)

    consistent = dp.length == bs.length
    if not tree.incomplete:
        consistent = consistent and tree.length == dp.length
        if not dp.incomplete:
            consistent = consistent and tree.solutions == dp.solutions
    return {"results": [tree, dp, bs], "consistent": consistent}


# =============================================================================
# 6. OUTPUT
# =============================================================================


def render_ascii_tree(root: TreeNode, max_lines: int = 200) -> str:
    lines = ["[ROOT] (level 0)"]

    def walk(node: TreeNode, prefix: str) -> None:
        for k, child in enumerate(node.children):
            if len(lines) >= max_lines:
                return
            last = k == len(node.children) - 1
            star = " ★" if child.on_lmis else ""
            lines.append(f"{prefix}{'└── ' if last else '├── '}{child.label()} [idx={child.index}, lv={child.level}]{star}")
            walk(child, prefix + ("    " if last else "│   "))

    walk(root, "")
    if len(lines) >= max_lines:
        lines.append(f"... (dipotong pada {max_lines} baris)")
    return "\n".join(lines)


def format_report(result: LMISResult, show_tree: bool = False, show_dp: bool = False) -> str:
    seq = result.sequence
    lines = [
        "=" * 72,
        f"Algoritma     : {result.algorithm}",
        f"Mode          : {mode_name(result.strict)}",
        f"Input (n={len(seq)})".ljust(14) + f": {', '.join(format_number(x) for x in seq)}",
        f"Panjang LMIS  : {result.length}",
        f"Total solusi  : {result.total_solutions}",
        f"Waktu         : {result.elapsed_ms:.4f} ms",
        "",
        "Daftar LMIS:",
    ]
    for k, solution in enumerate(result.solutions, 1):
        values = " -> ".join(format_number(x) for x in result.values(solution))
        lines.append(f"  {k:>2}. [{values}]  (indeks: {', '.join(map(str, solution))})")
    if not result.solutions:
        lines.append("  (tidak ada)")

    if result.metrics:
        m = result.metrics
        lines += [
            "",
            "Properti Tree (TG 02 Tree):",
            f"  Jumlah vertex (v)            : {m['vertices']}",
            f"  Jumlah edge (e)              : {m['edges']}",
            f"  Teorema 2-2 (e = v - 1)      : {'YA' if m['edges_is_v_minus_1'] else 'TIDAK'}",
            f"  Height (l_max) = panjang LMIS: {m['height']}",
            f"  Leaf                         : {m['leaves']}",
            f"  Pendant vertex (d = 1)       : {m['pendant']}",
            f"  Cut vertex (d > 1, T 2-5)    : {m['cut_vertices']}",
        ]

    if show_dp and result.dp_table:
        lines += ["", "Tabel DP:", "  idx | nilai | length | count | prev"]
        for row in result.dp_table:
            prev = ", ".join(map(str, row["prev"])) or "-"
            lines.append(
                f"  {row['index']:>3} | {format_number(row['value']):>5} | {row['length']:>6} | {row['count']:>5} | {prev}"
            )

    if result.notes:
        lines += [""] + [f"Catatan: {note}" for note in result.notes]

    if show_tree and result.tree:
        lines += ["", "Pohon LMIS (★ = simpul pada LMIS):", render_ascii_tree(result.tree)]

    lines.append("=" * 72)
    return "\n".join(lines)


def format_comparison(comparison: dict) -> str:
    lines = ["", "Perbandingan 3 algoritma:"]
    for r in comparison["results"]:
        lines.append(
            f"  {r.algorithm:20s} | panjang={r.length:<4} | solusi={r.total_solutions:<6} | {r.elapsed_ms:.4f} ms"
        )
    lines.append(f"Validasi silang: {'KONSISTEN' if comparison['consistent'] else 'TIDAK KONSISTEN'}")
    return "\n".join(lines)


def export_result(result: LMISResult, output_path: Union[str, Path]) -> Path:
    """Simpan hasil ke .json, .csv, atau teks (ekstensi lain)."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ext = path.suffix.lower()

    if ext == ".json":
        data = {
            "algorithm": result.algorithm,
            "mode": mode_name(result.strict),
            "sequence": result.sequence,
            "length": result.length,
            "total_solutions": result.total_solutions,
            "solutions": [{"values": result.values(s), "indices": s} for s in result.solutions],
            "tree_metrics": result.metrics,
            "notes": result.notes,
        }
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    elif ext == ".csv":
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["no", "panjang", "nilai", "indeks"])
            for k, s in enumerate(result.solutions, 1):
                writer.writerow([k, len(s), " ".join(format_number(x) for x in result.values(s)), " ".join(map(str, s))])
    else:
        path.write_text(format_report(result, show_tree=True, show_dp=True), encoding="utf-8")
    return path
