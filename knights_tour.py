#!/usr/bin/env python3
"""
Knight's Tour - Tugas Praktikum Teori Graph (EF234304)

Model graf:
  - Setiap kotak papan n x n adalah vertex.
  - Dua kotak dihubungkan edge jika kuda bisa melompat di antara keduanya (pola L).
  - Open tour   = Hamiltonian path  : mengunjungi semua vertex tepat sekali.
  - Closed tour = Hamiltonian cycle : open tour yang kotak terakhirnya
                  menyerang (bertetangga dengan) kotak awal.

Algoritma: DFS backtracking + aturan Warnsdorff
  (selalu coba dulu kotak dengan jumlah langkah lanjutan paling sedikit).

Contoh:
  python knights_tour.py --start a1
  python knights_tour.py --start d4 --closed --svg rute.svg
"""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional, Tuple

Square = Tuple[int, int]  # (baris, kolom), baris 0 = rank 1 (bawah papan)

MOVES = [(2, 1), (1, 2), (-1, 2), (-2, 1), (-2, -1), (-1, -2), (1, -2), (2, -1)]


def neighbors(square: Square, n: int) -> List[Square]:
    """Semua kotak yang bisa dicapai kuda dari square dalam satu langkah."""
    r, c = square
    return [(r + dr, c + dc) for dr, dc in MOVES if 0 <= r + dr < n and 0 <= c + dc < n]


def find_tour(n: int, start: Square, closed: bool) -> Optional[List[Square]]:
    """Kembalikan urutan kotak yang dikunjungi, atau None jika tidak ada tour."""
    # Graf kuda bipartit: kuda selalu pindah warna kotak. Jika jumlah kotak ganjil,
    # warna (baris+kolom genap) lebih banyak satu, sehingga:
    #   - closed tour (cycle) mustahil,
    #   - open tour harus mulai dari warna yang lebih banyak itu.
    if (n * n) % 2 == 1 and (closed or sum(start) % 2 == 1):
        return None

    # Cycle tidak punya titik awal: cari closed tour dari pojok a1 (cepat ditemukan),
    # lalu putar urutannya agar dimulai dari start. Pencarian langsung dari
    # beberapa kotak awal bisa backtracking sangat lama.
    if closed and start != (0, 0):
        cycle = find_tour(n, (0, 0), closed=True)
        if cycle is None:
            return None
        k = cycle.index(start)
        return cycle[k:] + cycle[:k]

    path = [start]
    visited = {start}

    def free_moves(square: Square) -> int:
        return sum(1 for nxt in neighbors(square, n) if nxt not in visited)

    def dfs() -> bool:
        if len(path) == n * n:
            return not closed or start in neighbors(path[-1], n)
        # Closed tour harus kembali ke start; kalau semua tetangga start
        # sudah terpakai, cabang ini pasti gagal.
        if closed and free_moves(start) == 0:
            return False

        candidates = [sq for sq in neighbors(path[-1], n) if sq not in visited]
        candidates.sort(key=free_moves)  # aturan Warnsdorff
        for square in candidates:
            path.append(square)
            visited.add(square)
            if dfs():
                return True
            path.pop()
            visited.remove(square)
        return False

    return path if dfs() else None


def is_valid_tour(path: List[Square], n: int, closed: bool) -> bool:
    every_square_once = len(path) == n * n and len(set(path)) == n * n
    knight_moves_only = all(b in neighbors(a, n) for a, b in zip(path, path[1:]))
    returns_to_start = not closed or path[0] in neighbors(path[-1], n)
    return every_square_once and knight_moves_only and returns_to_start


# =============================================================================
# INPUT / OUTPUT
# =============================================================================


def parse_square(text: str, n: int) -> Square:
    """'a1' -> (0, 0). Kolom a, b, c, ...; baris 1, 2, 3, ... dari bawah."""
    text = text.strip().lower()
    if len(text) < 2 or not text[0].isalpha() or not text[1:].isdigit():
        raise ValueError(f"Format kotak salah: '{text}' (contoh: a1)")
    row, col = int(text[1:]) - 1, ord(text[0]) - ord("a")
    if not (0 <= row < n and 0 <= col < n):
        raise ValueError(f"Kotak '{text}' di luar papan {n}x{n}")
    return row, col


def square_name(square: Square) -> str:
    return f"{chr(ord('a') + square[1])}{square[0] + 1}"


def format_board(path: List[Square], n: int) -> str:
    """Papan berisi nomor langkah ke berapa kuda tiba di kotak itu."""
    step = {square: k for k, square in enumerate(path, 1)}
    width = len(str(n * n))
    lines = []
    for row in range(n - 1, -1, -1):
        cells = " ".join(str(step.get((row, col), ".")).rjust(width) for col in range(n))
        lines.append(f"{row + 1:>2} | {cells}")
    lines.append("     " + " ".join(chr(ord("a") + col).rjust(width) for col in range(n)))
    return "\n".join(lines)


def tour_to_svg(path: List[Square], n: int, closed: bool, cell: int = 60) -> str:
    """Gambar rute seperti contoh di slide: garis antar pusat kotak."""
    size = n * cell

    def center(square: Square) -> Tuple[float, float]:
        row, col = square
        return col * cell + cell / 2, (n - 1 - row) * cell + cell / 2

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">',
        '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#222"/></marker></defs>',
    ]
    for row in range(n):
        for col in range(n):
            color = "#f0d9b5" if (row + col) % 2 else "#b58863"
            parts.append(f'<rect x="{col * cell}" y="{row * cell}" width="{cell}" height="{cell}" fill="{color}"/>')

    points = " ".join(f"{x:.0f},{y:.0f}" for x, y in map(center, path))
    parts.append(f'<polyline points="{points}" fill="none" stroke="#222" stroke-width="2" marker-end="url(#arrow)"/>')
    if closed:
        (x1, y1), (x2, y2) = center(path[-1]), center(path[0])
        parts.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="#c00" stroke-width="2" stroke-dasharray="6 4"/>')
    sx, sy = center(path[0])
    parts.append(f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="7" fill="#c00"/>')
    parts.append("</svg>")
    return "\n".join(parts)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Knight's Tour (Teori Graph)")
    parser.add_argument("--start", default="a1", help="Kotak awal, misal a1 atau d4 (default a1)")
    parser.add_argument("--closed", action="store_true", help="Cari closed tour (kembali ke kotak yang menyerang start)")
    parser.add_argument("--size", type=int, default=8, help="Ukuran papan n x n (default 8)")
    parser.add_argument("--svg", help="Simpan gambar rute ke file .svg")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not 1 <= args.size <= 8:
        print("Gagal: ukuran papan harus 1 sampai 8", file=sys.stderr)
        return 1
    try:
        start = parse_square(args.start, args.size)
    except ValueError as err:
        print(f"Gagal: {err}", file=sys.stderr)
        return 1

    kind = "Closed tour (Hamiltonian cycle)" if args.closed else "Open tour (Hamiltonian path)"
    print(f"{kind} | papan {args.size}x{args.size} | mulai dari {square_name(start)}")
    path = find_tour(args.size, start, args.closed)
    if path is None:
        print("Tidak ada tour untuk konfigurasi ini.")
        return 1

    print()
    print(format_board(path, args.size))
    print()
    print("Rute: " + " -> ".join(square_name(sq) for sq in path))
    if args.closed:
        print(f"Kotak terakhir {square_name(path[-1])} menyerang kotak awal {square_name(start)}.")
    print(f"Valid: {'YA' if is_valid_tour(path, args.size, args.closed) else 'TIDAK'}")

    if args.svg:
        with open(args.svg, "w", encoding="utf-8") as f:
            f.write(tour_to_svg(path, args.size, args.closed))
        print(f"Gambar rute disimpan ke: {args.svg}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
