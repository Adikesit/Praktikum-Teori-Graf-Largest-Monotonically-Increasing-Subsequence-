"""
LMIS (Largest Monotonically Increasing Subsequence) Engine
Tugas Praktikum 1 - Teori Graph (EF234304)
Departemen Teknik Informatika ITS

Mengimplementasikan penyelesaian permasalahan Largest Monotonically Increasing
Subsequence (LMIS) menggunakan pendekatan:
1. Tree-Based Search (sesuai materi TG 02 Tree, Halaman 3)
2. Dynamic Programming / DAG Longest Path O(n^2)
3. Patience Sorting / Binary Search O(n log n)

Dilengkapi analisis properti graf pohon (Teorema 2-1, Teorema 2-2, Teorema 2-5,
level, height, pendant vertex, internal vertex), parser input fleksibel,
generator uji, serta fitur ekspor laporan (TXT, JSON, CSV, SVG).
"""

from __future__ import annotations

import bisect
import csv
import html
import json
import math
import random
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple, Union

Number = Union[int, float]


PRESETS: Dict[str, Dict[str, object]] = {
    "slide3": {
        "name": "Contoh Slide 3 (TG 02 Tree)",
        "description": "Urutan bilangan resmi pada materi TG 02 Tree halaman 3",
        "sequence": [4, 1, 13, 7, 0, 2, 8, 11, 3],
    },
    "duplicates": {
        "name": "Duplikat (Strict vs Non-Decreasing)",
        "description": "Menguji perbedaan mode strictly increasing (<) dan non-decreasing (<=)",
        "sequence": [3, 1, 2, 2, 4, 2, 5],
    },
    "negative": {
        "name": "Bilangan Negatif & Nol",
        "description": "Menguji fleksibilitas terhadap nilai negatif dan nol",
        "sequence": [-5, 2, -3, 0, -1, 4, 1, 6],
    },
    "decimals": {
        "name": "Bilangan Desimal (Float)",
        "description": "Menguji fleksibilitas terhadap bilangan pecahan",
        "sequence": [1.5, 0.2, 2.8, 1.9, 3.4, 2.1, 4.0],
    },
    "decreasing": {
        "name": "Terurut Menurun (Worst-Case Panjang 1)",
        "description": "Semua elemen menurun sehingga panjang LMIS = 1",
        "sequence": [12, 9, 7, 5, 3, 1],
    },
    "increasing": {
        "name": "Terurut Menaik (Pohon Maksimal 2^n Simpul)",
        "description": "Semua elemen menaik sehingga seluruh urutan adalah LMIS tunggal",
        "sequence": [1, 2, 3, 4, 5, 6],
    },
}


@dataclass
class TreeNode:
    """Representasi sebuah simpul (vertex) pada Rooted LMIS Tree."""

    node_id: int
    seq_index: int  # -1 untuk dummy root
    value: Optional[Number]  # None untuk dummy root
    level: int  # Root memiliki level 0
    parent_id: Optional[int]
    build_order: int = 0
    children: List["TreeNode"] = field(default_factory=list)
    is_lmis_node: bool = False

    def label(self) -> str:
        if self.value is None:
            return "ROOT"
        return format_number(self.value)

    def to_dict(self) -> Dict[str, object]:
        return {
            "id": self.node_id,
            "seq_index": self.seq_index,
            "value": self.value,
            "label": self.label(),
            "level": self.level,
            "parent_id": self.parent_id,
            "build_order": self.build_order,
            "is_lmis_node": self.is_lmis_node,
            "is_leaf": len(self.children) == 0,
            "children": [child.to_dict() for child in self.children],
        }


@dataclass
class TreeMetrics:
    """Properti matematis Tree sesuai materi TG 02 Tree (Slide 2-9)."""

    vertex_count: int  # v
    edge_count: int  # epsilon (e)
    theorem_2_1_unique_path: bool  # Setiap pasang vertex terhubung path unik
    theorem_2_2_edge_formula: bool  # epsilon == v - 1
    max_level: int  # l_max (height tree = panjang LMIS)
    root_eccentricity: int  # E(root) = max d(root, v_i) = l_max
    pendant_vertex_count: int  # Vertex berderajat 1 (daun; root jika d(root)=1)
    leaf_count: int  # Jumlah leaf (simpul tanpa anak)
    internal_vertex_count: int  # Simpul non-pendant
    cut_vertex_count: int  # Teorema 2-5: vertex d(v) > 1
    total_root_to_leaf_paths: int
    truncated: bool = False
    max_nodes_limit: int = 10000

    def to_dict(self) -> Dict[str, object]:
        return {
            "vertex_count": self.vertex_count,
            "edge_count": self.edge_count,
            "theorem_2_1_unique_path": self.theorem_2_1_unique_path,
            "theorem_2_2_edge_formula": self.theorem_2_2_edge_formula,
            "max_level": self.max_level,
            "root_eccentricity": self.root_eccentricity,
            "pendant_vertex_count": self.pendant_vertex_count,
            "leaf_count": self.leaf_count,
            "internal_vertex_count": self.internal_vertex_count,
            "cut_vertex_count": self.cut_vertex_count,
            "total_root_to_leaf_paths": self.total_root_to_leaf_paths,
            "truncated": self.truncated,
            "max_nodes_limit": self.max_nodes_limit,
        }


@dataclass
class DPEntry:
    """Satu baris tabel Dynamic Programming untuk visualisasi edukatif."""

    index: int
    value: Number
    dp_length: int
    predecessors: List[int]
    path_count: int

    def to_dict(self) -> Dict[str, object]:
        return {
            "index": self.index,
            "value": self.value,
            "dp_length": self.dp_length,
            "predecessors": self.predecessors,
            "path_count": self.path_count,
        }


@dataclass
class LMISResult:
    """Hasil terpadu dari penyelesaian LMIS."""

    algorithm: str
    sequence: List[Number]
    strict: bool
    length: int
    subsequences: List[List[Number]]
    subsequence_indices: List[List[int]]
    total_optimal_count: int
    elapsed_ms: float
    truncated_solutions: bool = False
    tree_root: Optional[TreeNode] = None
    tree_metrics: Optional[TreeMetrics] = None
    dp_table: Optional[List[DPEntry]] = None
    notes: List[str] = field(default_factory=list)

    def to_dict(self, include_tree: bool = True) -> Dict[str, object]:
        data: Dict[str, object] = {
            "algorithm": self.algorithm,
            "sequence": self.sequence,
            "strict": self.strict,
            "mode_label": "Strictly Increasing (<)" if self.strict else "Non-Decreasing (<=)",
            "length": self.length,
            "subsequences": self.subsequences,
            "subsequence_indices": self.subsequence_indices,
            "total_optimal_count": self.total_optimal_count,
            "truncated_solutions": self.truncated_solutions,
            "elapsed_ms": round(self.elapsed_ms, 4),
            "notes": self.notes,
        }
        if include_tree and self.tree_root is not None:
            data["tree"] = self.tree_root.to_dict()
        if self.tree_metrics is not None:
            data["tree_metrics"] = self.tree_metrics.to_dict()
        if self.dp_table is not None:
            data["dp_table"] = [entry.to_dict() for entry in self.dp_table]
        return data


def format_number(val: Number) -> str:
    """Format bilangan dengan rapi tanpa .0 yang tidak perlu."""
    if isinstance(val, int):
        return str(val)
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    return f"{val:g}"


def _compare(a: Number, b: Number, strict: bool) -> bool:
    return a < b if strict else a <= b


def parse_sequence(raw_text: str) -> List[Number]:
    """
    Mem-parsing teks urutan bilangan secara fleksibel.
    Mendukung pemisah koma, spasi, titik koma, tab, newline, serta tanda kurung [ ].
    Mendukung bilangan bulat, negatif, dan desimal.
    """
    cleaned = raw_text.strip()
    if not cleaned:
        return []
    cleaned = cleaned.replace("[", " ").replace("]", " ").replace("(", " ").replace(")", " ")
    tokens = [tok for tok in re.split(r"[\s,;]+", cleaned) if tok]
    result: List[Number] = []
    for tok in tokens:
        try:
            fval = float(tok)
        except ValueError as exc:
            raise ValueError(f"Token bukan bilangan yang valid: '{tok}'") from exc
        if math.isnan(fval) or math.isinf(fval):
            raise ValueError(f"Bilangan tidak valid (NaN/Inf): '{tok}'")
        if re.fullmatch(r"[+-]?\d+", tok):
            result.append(int(tok))
        else:
            result.append(fval)
    return result


def load_sequence_from_file(path: Union[str, Path], column: Optional[int] = None) -> List[Number]:
    """Membaca urutan bilangan dari file .txt atau .csv."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"File tidak ditemukan: {file_path}")

    suffix = file_path.suffix.lower()
    if suffix == ".csv":
        values: List[Number] = []
        with file_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f)
            for row in reader:
                if not row:
                    continue
                cells = [row[column]] if (column is not None and column < len(row)) else row
                for cell in cells:
                    cell_str = cell.strip()
                    if not cell_str:
                        continue
                    try:
                        values.extend(parse_sequence(cell_str))
                    except ValueError:
                        # Abaikan header teks pada CSV
                        continue
        return values

    content = file_path.read_text(encoding="utf-8-sig")
    # Abaikan baris komentar yang diawali #
    lines = [line for line in content.splitlines() if not line.strip().startswith("#")]
    return parse_sequence("\n".join(lines))


def generate_random_sequence(
    length: int = 10,
    low: int = 0,
    high: int = 20,
    seed: Optional[int] = None,
    allow_float: bool = False,
    pattern: str = "random",
) -> List[Number]:
    """Menghasilkan urutan uji dengan beragam pola."""
    if length < 0:
        raise ValueError("Panjang urutan tidak boleh negatif.")
    if low > high:
        raise ValueError("Nilai minimum tidak boleh lebih besar dari maksimum.")
    rng = random.Random(seed)
    if length == 0:
        return []

    if allow_float:
        seq: List[Number] = [round(rng.uniform(low, high), 2) for _ in range(length)]
    else:
        seq = [rng.randint(low, high) for _ in range(length)]

    if pattern == "increasing":
        seq.sort()
    elif pattern == "decreasing":
        seq.sort(reverse=True)
    elif pattern == "nearly_sorted":
        seq.sort()
        swaps = max(1, length // 4)
        for _ in range(swaps):
            i = rng.randrange(length)
            j = rng.randrange(length)
            seq[i], seq[j] = seq[j], seq[i]
    elif pattern == "duplicates":
        span = max(1, min(4, int(high - low)))
        if allow_float:
            pool = [round(low + k * (span / 4), 2) for k in range(5)]
        else:
            pool = [low + k for k in range(span + 1)]
        seq = [rng.choice(pool) for _ in range(length)]

    return seq


def _compute_tree_metrics(root: TreeNode, truncated: bool, max_nodes: int) -> TreeMetrics:
    """
    Menghitung properti Tree sesuai definisi pada TG 02 Tree:
    - v = jumlah vertex, epsilon = jumlah edge
    - Teorema 2-1: path unik antar setiap pasang vertex
    - Teorema 2-2: epsilon = v - 1
    - Level l_i dan max level l_max (height)
    - Eccentricity root E(root) = l_max
    - Pendant vertex (d(v) = 1) vs Internal vertex (d(v) > 1)
    - Cut vertex (Teorema 2-5: d(v) > 1)
    """
    vertex_count = 0
    edge_count = 0
    max_level = 0
    pendant_count = 0
    leaf_count = 0
    cut_vertex_count = 0
    total_paths = 0

    stack = [root]
    visited_ids = set()
    has_cycle = False

    while stack:
        node = stack.pop()
        if node.node_id in visited_ids:
            has_cycle = True
            continue
        visited_ids.add(node.node_id)
        vertex_count += 1
        if node.level > max_level:
            max_level = node.level

        # Derajat undirected vertex pada tree
        degree = len(node.children) + (0 if node.parent_id is None else 1)
        if degree == 1:
            pendant_count += 1
        if degree > 1:
            cut_vertex_count += 1

        if not node.children:
            leaf_count += 1
            total_paths += 1
        else:
            edge_count += len(node.children)
            for child in node.children:
                stack.append(child)

    internal_count = vertex_count - pendant_count
    is_valid_tree = (not has_cycle) and (edge_count == vertex_count - 1)

    return TreeMetrics(
        vertex_count=vertex_count,
        edge_count=edge_count,
        theorem_2_1_unique_path=is_valid_tree,
        theorem_2_2_edge_formula=(edge_count == vertex_count - 1),
        max_level=max_level,
        root_eccentricity=max_level,
        pendant_vertex_count=pendant_count,
        leaf_count=leaf_count,
        internal_vertex_count=internal_count,
        cut_vertex_count=cut_vertex_count,
        total_root_to_leaf_paths=total_paths,
        truncated=truncated,
        max_nodes_limit=max_nodes,
    )


def solve_tree(
    sequence: Sequence[Number],
    strict: bool = True,
    max_nodes: int = 10000,
    max_solutions: int = 500,
) -> LMISResult:
    """
    Menyelesaikan LMIS dengan membangun Rooted Tree sesuai TG 02 Tree Halaman 3:
    - Root kosong (dummy root) di level 0.
    - Anak-anak root (level 1) adalah seluruh elemen urutan a[0..n-1].
    - Setiap simpul (i, a[i]) memiliki anak (j, a[j]) untuk semua j > i
      yang memenuhi a[j] > a[i] (strict=True) atau a[j] >= a[i] (strict=False).
    - Setiap lintasan dari root ke simpul manapun membentuk sebuah monotonically
      increasing subsequence.
    - LMIS adalah lintasan terpanjang (kedalaman maksimum l_max) pada tree.
    """
    t0 = time.perf_counter()
    seq = list(sequence)
    n = len(seq)
    notes: List[str] = []

    root = TreeNode(node_id=0, seq_index=-1, value=None, level=0, parent_id=None, build_order=0)
    if n == 0:
        metrics = _compute_tree_metrics(root, truncated=False, max_nodes=max_nodes)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return LMISResult(
            algorithm="tree",
            sequence=seq,
            strict=strict,
            length=0,
            subsequences=[],
            subsequence_indices=[],
            total_optimal_count=0,
            elapsed_ms=elapsed_ms,
            tree_root=root,
            tree_metrics=metrics,
            notes=["Urutan kosong: tidak terdapat subsequence."],
        )

    next_id = 1
    truncated = False

    def build_subtree(parent: TreeNode, start_idx: int) -> None:
        nonlocal next_id, truncated
        for j in range(start_idx, n):
            if parent.value is None or _compare(parent.value, seq[j], strict):
                if next_id >= max_nodes:
                    truncated = True
                    return
                child = TreeNode(
                    node_id=next_id,
                    seq_index=j,
                    value=seq[j],
                    level=parent.level + 1,
                    parent_id=parent.node_id,
                    build_order=next_id,
                )
                next_id += 1
                parent.children.append(child)
                build_subtree(child, j + 1)
                if truncated:
                    return

    build_subtree(root, 0)

    metrics = _compute_tree_metrics(root, truncated=truncated, max_nodes=max_nodes)
    max_len = metrics.max_level

    # Telusuri semua lintasan dengan kedalaman == max_len dan tandai simpul LMIS
    all_index_paths: List[List[int]] = []
    total_optimal = 0
    truncated_solutions = False

    def collect_lmis(node: TreeNode, idx_path: List[int]) -> bool:
        nonlocal total_optimal, truncated_solutions
        if node.level == max_len and node.level > 0:
            node.is_lmis_node = True
            total_optimal += 1
            if len(all_index_paths) < max_solutions:
                all_index_paths.append(list(idx_path))
            else:
                truncated_solutions = True
            return True

        on_optimal = False
        for child in node.children:
            idx_path.append(child.seq_index)
            if collect_lmis(child, idx_path):
                on_optimal = True
            idx_path.pop()
        if on_optimal:
            node.is_lmis_node = True
        return on_optimal

    collect_lmis(root, [])
    subsequences = [[seq[i] for i in path] for path in all_index_paths]

    if truncated:
        notes.append(
            f"Pohon dibatasi hingga {max_nodes} simpul karena ukuran pohon eksplisit "
            f"tumbuh eksponensial O(2^n). Gunakan algoritma DP atau Binary Search "
            f"untuk hasil eksak pada urutan panjang."
        )
    if truncated_solutions:
        notes.append(
            f"Jumlah solusi optimal ({total_optimal}) melebihi batas tampilan ({max_solutions})."
        )

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return LMISResult(
        algorithm="tree",
        sequence=seq,
        strict=strict,
        length=max_len,
        subsequences=subsequences,
        subsequence_indices=all_index_paths,
        total_optimal_count=total_optimal,
        elapsed_ms=elapsed_ms,
        truncated_solutions=truncated_solutions,
        tree_root=root,
        tree_metrics=metrics,
        notes=notes,
    )


def solve_dp(
    sequence: Sequence[Number],
    strict: bool = True,
    max_solutions: int = 500,
) -> LMISResult:
    """
    Menyelesaikan LMIS dengan Dynamic Programming / DAG Longest Path O(n^2).
    Mampu menghitung total seluruh solusi optimal secara eksak dan merekonstruksi
    hingga max_solutions lintasan optimal tanpa ledakan simpul pohon O(2^n).
    """
    t0 = time.perf_counter()
    seq = list(sequence)
    n = len(seq)
    if n == 0:
        return LMISResult(
            algorithm="dp",
            sequence=seq,
            strict=strict,
            length=0,
            subsequences=[],
            subsequence_indices=[],
            total_optimal_count=0,
            elapsed_ms=(time.perf_counter() - t0) * 1000.0,
            dp_table=[],
            notes=["Urutan kosong: tidak terdapat subsequence."],
        )

    dp = [1] * n
    counts = [1] * n
    preds: List[List[int]] = [[] for _ in range(n)]

    for i in range(n):
        for j in range(i):
            if _compare(seq[j], seq[i], strict):
                cand = dp[j] + 1
                if cand > dp[i]:
                    dp[i] = cand
                    preds[i] = [j]
                    counts[i] = counts[j]
                elif cand == dp[i]:
                    preds[i].append(j)
                    counts[i] += counts[j]

    max_len = max(dp)
    end_indices = [i for i in range(n) if dp[i] == max_len]
    total_optimal = sum(counts[i] for i in end_indices)

    # Rekonstruksi lintasan optimal secara terurut sesuai urutan indeks
    # (sama dengan urutan traversal kiri-ke-kanan pada LMIS Tree)
    dp_table = [
        DPEntry(
            index=i,
            value=seq[i],
            dp_length=dp[i],
            predecessors=list(preds[i]),
            path_count=counts[i],
        )
        for i in range(n)
    ]

    # Bangun forward adjacency hanya pada edge optimal agar urutan solusi konsisten kiri-ke-kanan
    dp_from = [1] * n
    next_optimal: List[List[int]] = [[] for _ in range(n)]
    for i in range(n - 1, -1, -1):
        for j in range(i + 1, n):
            if _compare(seq[i], seq[j], strict):
                cand = 1 + dp_from[j]
                if cand > dp_from[i]:
                    dp_from[i] = cand
                    next_optimal[i] = [j]
                elif cand == dp_from[i]:
                    next_optimal[i].append(j)

    all_index_paths: List[List[int]] = []
    truncated_solutions = False

    def dfs_reconstruct(curr: int, path: List[int]) -> None:
        nonlocal truncated_solutions
        if len(all_index_paths) >= max_solutions:
            truncated_solutions = True
            return
        if len(path) == max_len:
            all_index_paths.append(list(path))
            return
        for nxt in next_optimal[curr]:
            path.append(nxt)
            dfs_reconstruct(nxt, path)
            path.pop()
            if truncated_solutions:
                return

    for start in range(n):
        if dp_from[start] == max_len:
            dfs_reconstruct(start, [start])
            if truncated_solutions:
                break

    subsequences = [[seq[i] for i in path] for path in all_index_paths]
    notes: List[str] = []
    if truncated_solutions or total_optimal > len(all_index_paths):
        truncated_solutions = True
        notes.append(
            f"Total terdapat {total_optimal} LMIS optimal; ditampilkan {len(all_index_paths)} pertama."
        )

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return LMISResult(
        algorithm="dp",
        sequence=seq,
        strict=strict,
        length=max_len,
        subsequences=subsequences,
        subsequence_indices=all_index_paths,
        total_optimal_count=total_optimal,
        elapsed_ms=elapsed_ms,
        truncated_solutions=truncated_solutions,
        dp_table=dp_table,
        notes=notes,
    )


def solve_binary_search(
    sequence: Sequence[Number],
    strict: bool = True,
) -> LMISResult:
    """
    Menyelesaikan LMIS dengan Patience Sorting + Binary Search O(n log n).
    Sangat cepat untuk urutan sangat besar (puluhan ribu elemen).
    Mengembalikan panjang eksak dan satu LMIS optimal.
    """
    t0 = time.perf_counter()
    seq = list(sequence)
    n = len(seq)
    if n == 0:
        return LMISResult(
            algorithm="binary_search",
            sequence=seq,
            strict=strict,
            length=0,
            subsequences=[],
            subsequence_indices=[],
            total_optimal_count=0,
            elapsed_ms=(time.perf_counter() - t0) * 1000.0,
            notes=["Urutan kosong: tidak terdapat subsequence."],
        )

    tails_val: List[Number] = []
    tails_idx: List[int] = []
    prev_idx = [-1] * n

    for i, val in enumerate(seq):
        pos = bisect.bisect_left(tails_val, val) if strict else bisect.bisect_right(tails_val, val)
        if pos == len(tails_val):
            tails_val.append(val)
            tails_idx.append(i)
        else:
            tails_val[pos] = val
            tails_idx[pos] = i
        if pos > 0:
            prev_idx[i] = tails_idx[pos - 1]

    # Rekonstruksi satu LMIS optimal
    idx_path: List[int] = []
    curr = tails_idx[-1]
    while curr != -1:
        idx_path.append(curr)
        curr = prev_idx[curr]
    idx_path.reverse()

    subseq = [seq[i] for i in idx_path]
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return LMISResult(
        algorithm="binary_search",
        sequence=seq,
        strict=strict,
        length=len(subseq),
        subsequences=[subseq],
        subsequence_indices=[idx_path],
        total_optimal_count=1,
        elapsed_ms=elapsed_ms,
        notes=[
            "Algoritma Patience Sorting O(n log n) mengembalikan 1 solusi optimal "
            "dengan kinerja optimal untuk input berukuran besar."
        ],
    )


def compare_algorithms(
    sequence: Sequence[Number],
    strict: bool = True,
    max_tree_nodes: int = 10000,
) -> Dict[str, object]:
    """Menjalankan dan membandingkan ketiga algoritma serta memverifikasi konsistensi hasil."""
    seq = list(sequence)
    res_tree = solve_tree(seq, strict=strict, max_nodes=max_tree_nodes)
    res_dp = solve_dp(seq, strict=strict)
    res_bs = solve_binary_search(seq, strict=strict)

    tree_truncated = bool(res_tree.tree_metrics and res_tree.tree_metrics.truncated)
    consistent = (res_dp.length == res_bs.length) and (
        tree_truncated or (res_tree.length == res_dp.length)
    )
    if not tree_truncated and not res_tree.truncated_solutions and not res_dp.truncated_solutions:
        consistent = consistent and (res_tree.subsequence_indices == res_dp.subsequence_indices)

    return {
        "sequence": seq,
        "strict": strict,
        "consistent": consistent,
        "tree_truncated": tree_truncated,
        "results": {
            "tree": res_tree,
            "dp": res_dp,
            "binary_search": res_bs,
        },
        "summary": [
            {
                "algorithm": "Tree-Based Search (Slide 3)",
                "complexity": "O(2^n) worst-case",
                "length": res_tree.length,
                "solutions_found": res_tree.total_optimal_count,
                "elapsed_ms": round(res_tree.elapsed_ms, 4),
                "extra": (
                    f"v={res_tree.tree_metrics.vertex_count}, e={res_tree.tree_metrics.edge_count}"
                    + (" [TRUNCATED]" if tree_truncated else "")
                    if res_tree.tree_metrics
                    else "-"
                ),
            },
            {
                "algorithm": "Dynamic Programming (DAG)",
                "complexity": "O(n^2)",
                "length": res_dp.length,
                "solutions_found": res_dp.total_optimal_count,
                "elapsed_ms": round(res_dp.elapsed_ms, 4),
                "extra": f"n={len(seq)} tabel DP",
            },
            {
                "algorithm": "Patience Sorting (Binary Search)",
                "complexity": "O(n log n)",
                "length": res_bs.length,
                "solutions_found": len(res_bs.subsequences),
                "elapsed_ms": round(res_bs.elapsed_ms, 4),
                "extra": "1 solusi optimal (skala besar)",
            },
        ],
    }


def render_ascii_tree(root: TreeNode, max_lines: int = 180) -> str:
    """Merender LMIS Tree dalam format Unicode box-drawing untuk CLI & laporan teks."""
    lines: List[str] = []
    truncated = False

    def _walk(node: TreeNode, prefix: str, is_last: bool, is_root: bool) -> None:
        nonlocal truncated
        if len(lines) >= max_lines:
            truncated = True
            return
        star = " ★" if (node.is_lmis_node and not is_root) else ""
        if is_root:
            lines.append(f"[ROOT] (level 0)")
        else:
            branch = "└── " if is_last else "├── "
            lines.append(
                f"{prefix}{branch}{node.label()} [idx={node.seq_index}, lv={node.level}]{star}"
            )
        child_prefix = "" if is_root else (prefix + ("    " if is_last else "│   "))
        for idx, child in enumerate(node.children):
            _walk(child, child_prefix, idx == len(node.children) - 1, False)
            if truncated:
                return

    _walk(root, "", True, True)
    if truncated:
        lines.append(f"... (tampilan pohon dipotong pada {max_lines} baris)")
    return "\n".join(lines)


def export_svg_tree(
    root: TreeNode,
    title: str = "Largest Monotonically Increasing Subsequence (LMIS) Tree",
    max_nodes_render: int = 400,
) -> str:
    """
    Menghasilkan diagram pohon SVG beresolusi tinggi yang dapat langsung dibuka
    di browser atau disisipkan ke slide presentasi.
    """
    # Hitung posisi X menggunakan leaf-order layout agar tidak ada simpul bertumpuk
    coords: Dict[int, Tuple[float, float]] = {}
    nodes_by_id: Dict[int, TreeNode] = {}
    edges: List[Tuple[int, int, bool]] = []

    node_r = 18.0
    x_step = 48.0
    y_step = 76.0
    margin_x = 40.0
    margin_y = 66.0

    leaf_cursor = 0
    total_rendered = 0
    clipped = False

    def assign_layout(node: TreeNode) -> Optional[float]:
        nonlocal leaf_cursor, total_rendered, clipped
        if total_rendered >= max_nodes_render:
            clipped = True
            return None
        total_rendered += 1
        nodes_by_id[node.node_id] = node

        child_xs: List[float] = []
        for child in node.children:
            cx = assign_layout(child)
            if cx is not None:
                child_xs.append(cx)
                edges.append((node.node_id, child.node_id, node.is_lmis_node and child.is_lmis_node))

        if not child_xs:
            x = margin_x + leaf_cursor * x_step
            leaf_cursor += 1
        else:
            x = (child_xs[0] + child_xs[-1]) / 2.0

        y = margin_y + node.level * y_step
        coords[node.node_id] = (x, y)
        return x

    assign_layout(root)

    if not coords:
        return '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="100"></svg>'

    max_x = max(x for x, _ in coords.values()) + margin_x
    max_y = max(y for _, y in coords.values()) + margin_y
    width = max(560.0, max_x)
    height = max(240.0, max_y)

    parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
        f'viewBox="0 0 {width:.0f} {height:.0f}" style="font-family: Inter, Segoe UI, Arial, sans-serif; background:#0f172a;">',
        f'  <text x="24" y="32" fill="#f8fafc" font-size="16" font-weight="700">{html.escape(title)}</text>',
        '  <circle cx="24" cy="48" r="5" fill="#10b981"/>'
        '<text x="34" y="52" fill="#94a3b8" font-size="11">Jalur LMIS Optimal</text>'
        '<circle cx="155" cy="48" r="5" fill="#334155" stroke="#64748b"/>'
        '<text x="165" y="52" fill="#94a3b8" font-size="11">Simpul Lainnya</text>',
    ]
    if clipped:
        parts.append(
            f'  <text x="{width - 24:.0f}" y="32" text-anchor="end" fill="#fbbf24" font-size="11">'
            f"Ditampilkan {max_nodes_render} simpul pertama</text>"
        )

    # Edges dulu agar berada di belakang lingkaran simpul
    for pid, cid, is_opt in edges:
        x1, y1 = coords[pid]
        x2, y2 = coords[cid]
        stroke = "#10b981" if is_opt else "#475569"
        sw = "2.8" if is_opt else "1.4"
        parts.append(
            f'  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round"/>'
        )

    # Nodes
    for nid, (x, y) in coords.items():
        node = nodes_by_id[nid]
        if node.value is None:
            fill, stroke, txt_fill = "#1e293b", "#38bdf8", "#38bdf8"
            label = "∅"
        elif node.is_lmis_node:
            fill, stroke, txt_fill = "#065f46", "#34d399", "#ecfdf5"
            label = node.label()
        else:
            fill, stroke, txt_fill = "#1e293b", "#64748b", "#e2e8f0"
            label = node.label()

        font_size = 12 if len(label) <= 3 else (10 if len(label) <= 5 else 8)
        parts.append(
            f'  <g>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{node_r:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
            f'<text x="{x:.1f}" y="{y + 4:.1f}" text-anchor="middle" fill="{txt_fill}" '
            f'font-size="{font_size}" font-weight="600">{html.escape(label)}</text>'
            f"</g>"
        )

    parts.append("</svg>")
    return "\n".join(parts)


def format_report_text(result: LMISResult, include_tree_ascii: bool = True) -> str:
    """Menyusun laporan lengkap hasil LMIS dalam format teks rapi."""
    lines: List[str] = [
        "=" * 72,
        "LAPORAN LARGEST MONOTONICALLY INCREASING SUBSEQUENCE (LMIS)",
        "Tugas Praktikum 1 - Teori Graph (EF234304)",
        "=" * 72,
        f"Algoritma       : {result.algorithm.upper()}",
        f"Mode            : {'Strictly Increasing (<)' if result.strict else 'Non-Decreasing (<=)'}",
        f"Input Urutan    : {', '.join(format_number(x) for x in result.sequence)} (n = {len(result.sequence)})",
        f"Panjang LMIS    : {result.length}",
        f"Total Solusi    : {result.total_optimal_count}",
        f"Waktu Eksekusi  : {result.elapsed_ms:.4f} ms",
        "",
        "Daftar LMIS Optimal:",
    ]
    if not result.subsequences:
        lines.append("  (tidak ada)")
    else:
        for i, (sub, idxs) in enumerate(zip(result.subsequences, result.subsequence_indices), 1):
            val_str = " -> ".join(format_number(x) for x in sub)
            idx_str = ", ".join(str(idx) for idx in idxs)
            lines.append(f"  {i:>2}. [{val_str}]  (indeks: {idx_str})")

    if result.tree_metrics is not None:
        m = result.tree_metrics
        lines.extend(
            [
                "",
                "Analisis Properti Tree (TG 02 Tree):",
                f"  - Jumlah Vertex (v)               : {m.vertex_count}",
                f"  - Jumlah Edge (ε)                 : {m.edge_count}",
                f"  - Validasi Teorema 2-1 (Path Unik): {'TERPENUHI' if m.theorem_2_1_unique_path else 'TIDAK'}",
                f"  - Validasi Teorema 2-2 (ε = v - 1): {'TERPENUHI' if m.theorem_2_2_edge_formula else 'TIDAK'} ({m.edge_count} == {m.vertex_count - 1})",
                f"  - Height / Max Level (l_max)      : {m.max_level} (= Panjang LMIS)",
                f"  - Eccentricity Root E(root)       : {m.root_eccentricity}",
                f"  - Jumlah Leaf (Simpul Ujung)      : {m.leaf_count}",
                f"  - Jumlah Pendant Vertex (d=1)     : {m.pendant_vertex_count}",
                f"  - Jumlah Cut Vertex (d>1, T 2-5)  : {m.cut_vertex_count}",
                f"  - Total Lintasan Root-ke-Leaf     : {m.total_root_to_leaf_paths}",
            ]
        )

    if result.notes:
        lines.append("")
        lines.append("Catatan:")
        for note in result.notes:
            lines.append(f"  * {note}")

    if include_tree_ascii and result.tree_root is not None:
        lines.append("")
        lines.append("Visualisasi Pohon LMIS (★ = simpul pada jalur LMIS optimal):")
        lines.append(render_ascii_tree(result.tree_root))

    lines.append("=" * 72)
    return "\n".join(lines)


def export_result(result: LMISResult, output_path: Union[str, Path]) -> Path:
    """Mengekspor hasil ke format .txt, .json, .csv, atau .svg sesuai ekstensi file."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ext = path.suffix.lower()

    if ext == ".json":
        path.write_text(
            json.dumps(result.to_dict(include_tree=True), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    elif ext == ".csv":
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["No", "Panjang", "LMIS_Values", "LMIS_Indices"])
            for i, (sub, idxs) in enumerate(
                zip(result.subsequences, result.subsequence_indices), 1
            ):
                writer.writerow(
                    [
                        i,
                        len(sub),
                        " ".join(format_number(x) for x in sub),
                        " ".join(str(idx) for idx in idxs),
                    ]
                )
    elif ext == ".svg":
        tree_root = result.tree_root
        if tree_root is None:
            tree_root = solve_tree(result.sequence, strict=result.strict).tree_root
        assert tree_root is not None
        svg = export_svg_tree(
            tree_root,
            title=f"LMIS Tree | Input: {', '.join(format_number(x) for x in result.sequence[:15])}",
        )
        path.write_text(svg, encoding="utf-8")
    else:
        path.write_text(format_report_text(result, include_tree_ascii=True), encoding="utf-8")

    return path
