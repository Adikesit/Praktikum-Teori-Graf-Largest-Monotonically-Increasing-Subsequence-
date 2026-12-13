#!/usr/bin/env python3
"""
CLI untuk LMIS Solver - Tugas Praktikum 1 Teori Graph (EF234304)

Contoh:
  python cli.py                                        # menu interaktif
  python cli.py --input "4, 1, 13, 7, 0, 2, 8, 11, 3" --ascii --compare
  python cli.py --file sample_data.csv --mode dp --dp-table
  python cli.py --random 12 --low -5 --high 20 --compare
"""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from lmis_engine import (
    Number,
    compare_algorithms,
    export_result,
    format_comparison,
    format_number,
    format_report,
    generate_random_sequence,
    load_sequence_from_file,
    mode_name,
    parse_sequence,
    solve_binary_search,
    solve_dp,
    solve_tree,
)

SOLVERS = {"tree": solve_tree, "dp": solve_dp, "bs": solve_binary_search}

PRESETS = {
    "duplikat": [3, 1, 2, 2, 4, 2, 5],
    "negatif": [-5, 2, -3, 0, -1, 4, 1, 6],
    "desimal": [1.5, 0.2, 2.8, 1.9, 3.4, 2.1, 4.0],
    "menurun": [12, 9, 7, 5, 3, 1],
    "menaik": [1, 2, 3, 4, 5, 6],
}


# =============================================================================
# MODE ARGUMEN
# =============================================================================


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="LMIS Solver (Teori Graph - TG 02 Tree)")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("-i", "--input", help="Urutan bilangan, misal: '4, 1, 13, 7'")
    source.add_argument("-f", "--file", help="Baca urutan dari file .txt atau .csv")
    source.add_argument("-p", "--preset", choices=PRESETS, help="Pakai contoh bawaan")
    source.add_argument("--random", type=int, metavar="N", help="Buat N bilangan acak")
    parser.add_argument("--low", type=int, default=0, help="Batas bawah --random (default 0)")
    parser.add_argument("--high", type=int, default=20, help="Batas atas --random (default 20)")
    parser.add_argument("--seed", type=int, help="Seed untuk --random")
    parser.add_argument("-m", "--mode", choices=SOLVERS, default="tree", help="Algoritma (default tree)")
    parser.add_argument("--non-decreasing", action="store_true", help="Pakai <= alih-alih <")
    parser.add_argument("--ascii", action="store_true", help="Tampilkan pohon ASCII (mode tree)")
    parser.add_argument("--dp-table", action="store_true", help="Tampilkan tabel DP (mode dp)")
    parser.add_argument("--compare", action="store_true", help="Bandingkan ketiga algoritma")
    parser.add_argument("--export", help="Simpan hasil ke file (.txt, .json, .csv)")
    return parser


def read_sequence(args: argparse.Namespace) -> List[Number]:
    if args.input is not None:
        return parse_sequence(args.input)
    if args.file is not None:
        return load_sequence_from_file(args.file)
    if args.preset is not None:
        return list(PRESETS[args.preset])
    return generate_random_sequence(args.random, args.low, args.high, args.seed)


def run_once(args: argparse.Namespace) -> None:
    sequence = read_sequence(args)
    strict = not args.non_decreasing
    result = SOLVERS[args.mode](sequence, strict)
    print(format_report(result, show_tree=args.ascii, show_dp=args.dp_table))
    if args.compare:
        print(format_comparison(compare_algorithms(sequence, strict)))
    if args.export:
        print(f"Hasil disimpan ke: {export_result(result, args.export).resolve()}")


# =============================================================================
# MODE INTERAKTIF
# =============================================================================

MENU = """
Pilih menu:
  1. Selesaikan dengan Tree-Based Search + pohon ASCII
  2. Selesaikan dengan Dynamic Programming + tabel DP
  3. Selesaikan dengan Binary Search
  4. Bandingkan ketiga algoritma
  5. Input urutan manual
  6. Pilih preset contoh
  7. Buat urutan acak
  8. Impor urutan dari file (.txt / .csv)
  9. Ganti mode (< atau <=)
 10. Ekspor hasil terakhir (.txt / .json / .csv)
  0. Keluar"""


def ask(prompt: str, default: str = "") -> str:
    return input(prompt).strip() or default


def interactive() -> None:
    sequence: List[Number] = []
    strict = True
    last_result = None

    while True:
        shown = ", ".join(format_number(x) for x in sequence[:20])
        if len(sequence) > 20:
            shown += ", ..."
        print(f"\nUrutan aktif (n={len(sequence)}): [{shown}]")
        print(f"Mode aktif: {mode_name(strict)}")
        print(MENU)
        choice = ask("\nPilihan [0-10]: ")

        try:
            if choice == "0":
                break
            elif choice in ("1", "2", "3"):
                solver = [solve_tree, solve_dp, solve_binary_search][int(choice) - 1]
                last_result = solver(sequence, strict)
                print(format_report(last_result, show_tree=choice == "1", show_dp=choice == "2"))
            elif choice == "4":
                print(format_comparison(compare_algorithms(sequence, strict)))
            elif choice == "5":
                sequence = parse_sequence(ask("Masukkan bilangan (pisahkan koma/spasi): "))
            elif choice == "6":
                names = list(PRESETS)
                for k, name in enumerate(names, 1):
                    print(f"  {k}. {name}: {PRESETS[name]}")
                pick = int(ask(f"Pilih [1-{len(names)}]: ", "0"))
                if not 1 <= pick <= len(names):
                    raise ValueError("Pilihan preset tidak ada.")
                sequence = list(PRESETS[names[pick - 1]])
            elif choice == "7":
                length = int(ask("Panjang (default 10): ", "10"))
                low = int(ask("Minimum (default 0): ", "0"))
                high = int(ask("Maksimum (default 20): ", "20"))
                sequence = generate_random_sequence(length, low, high)
            elif choice == "8":
                sequence = load_sequence_from_file(ask("Path file: "))
            elif choice == "9":
                strict = not strict
            elif choice == "10":
                if last_result is None:
                    raise ValueError("Belum ada hasil. Jalankan menu 1-3 dulu.")
                path = export_result(last_result, ask("Nama file (default lmis_output.txt): ", "lmis_output.txt"))
                print(f"Hasil disimpan ke: {path.resolve()}")
            else:
                print("Pilihan tidak dikenali.")
        except (ValueError, OSError) as err:
            print(f"Gagal: {err}")


def main(argv: Optional[List[str]] = None) -> int:
    # Agar karakter ε, ★, └── tidak error saat output Windows dialihkan ke file/pipe.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_arg_parser().parse_args(argv)
    has_input = any(x is not None for x in (args.input, args.file, args.preset, args.random))
    if not has_input:
        interactive()
        return 0
    try:
        run_once(args)
    except (ValueError, OSError) as err:
        print(f"Gagal: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
