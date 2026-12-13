#!/usr/bin/env python3
"""
CLI Interaktif & Command-Line Tool untuk LMIS Solver
Tugas Praktikum 1 - Teori Graph (EF234304)

Cara pakai cepat:
  python3 cli.py                                         # Mode interaktif penuh
  python3 cli.py --preset slide3 --ascii --compare       # Uji contoh Slide 3
  python3 cli.py --input "4, 1, 13, 7, 0, 2, 8, 11, 3"   # Input langsung
  python3 cli.py --file sample_data.csv --compare        # Baca dari file CSV/TXT
  python3 cli.py --serve                                 # Jalankan Web Visualizer
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from lmis_engine import (
    LMISResult,
    Number,
    PRESETS,
    compare_algorithms,
    export_result,
    format_number,
    format_report_text,
    generate_random_sequence,
    load_sequence_from_file,
    parse_sequence,
    render_ascii_tree,
    solve_binary_search,
    solve_dp,
    solve_tree,
)

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text

    _HAS_RICH = True
    console = Console()
except Exception:
    _HAS_RICH = False
    console = None


def _print_header() -> None:
    title = "LMIS SOLVER — Largest Monotonically Increasing Subsequence"
    subtitle = "Tugas Praktikum 1 • Teori Graph (EF234304) • Materi TG 02 Tree (Hal. 3)"
    if _HAS_RICH and console is not None:
        console.print(
            Panel.fit(
                f"[bold cyan]{title}[/bold cyan]\n[dim]{subtitle}[/dim]",
                border_style="green",
            )
        )
    else:
        print("=" * 72)
        print(title)
        print(subtitle)
        print("=" * 72)


def _print_result(result: LMISResult, show_ascii: bool = False, show_dp: bool = False) -> None:
    mode_str = "Strictly Increasing (<)" if result.strict else "Non-Decreasing (<=)"
    seq_preview = ", ".join(format_number(x) for x in result.sequence[:30])
    if len(result.sequence) > 30:
        seq_preview += f", ... (total {len(result.sequence)} elemen)"

    if _HAS_RICH and console is not None:
        info = (
            f"[bold]Algoritma:[/bold] [cyan]{result.algorithm.upper()}[/cyan]   "
            f"[bold]Mode:[/bold] [yellow]{mode_str}[/yellow]   "
            f"[bold]Waktu:[/bold] [magenta]{result.elapsed_ms:.4f} ms[/magenta]\n"
            f"[bold]Input (n={len(result.sequence)}):[/bold] {seq_preview}\n"
            f"[bold]Panjang LMIS (l_max):[/bold] [bold green]{result.length}[/bold green]   "
            f"[bold]Total Solusi Optimal:[/bold] [bold green]{result.total_optimal_count}[/bold green]"
        )
        console.print(Panel(info, title="Ringkasan Hasil LMIS", border_style="cyan"))

        if result.subsequences:
            sol_table = Table(title="Daftar LMIS Optimal", show_lines=False)
            sol_table.add_column("No", justify="right", style="dim")
            sol_table.add_column("Subsequence", style="bold green")
            sol_table.add_column("Indeks (0-based)", style="cyan")
            for idx, (sub, pos) in enumerate(
                zip(result.subsequences[:30], result.subsequence_indices[:30]), 1
            ):
                sol_table.add_row(
                    str(idx),
                    " → ".join(format_number(x) for x in sub),
                    ", ".join(str(p) for p in pos),
                )
            console.print(sol_table)
            if len(result.subsequences) > 30:
                console.print(
                    f"[dim]... dan {len(result.subsequences) - 30} solusi lainnya "
                    f"(gunakan fitur export untuk melihat semua).[/dim]"
                )

        if result.tree_metrics is not None:
            m = result.tree_metrics
            tm_table = Table(title="Properti Graf Pohon (TG 02 Tree)", show_lines=False)
            tm_table.add_column("Properti / Teorema", style="bold")
            tm_table.add_column("Nilai", justify="right", style="cyan")
            tm_table.add_column("Keterangan", style="dim")
            tm_table.add_row("Jumlah Vertex (v)", str(m.vertex_count), "Termasuk dummy root ∅")
            tm_table.add_row("Jumlah Edge (ε)", str(m.edge_count), "Sisi penghubung parent-child")
            tm_table.add_row(
                "Teorema 2-1 (Path Unik)",
                "VALID" if m.theorem_2_1_unique_path else "TIDAK",
                "Setiap pasang vertex terhubung path unik",
            )
            tm_table.add_row(
                "Teorema 2-2 (ε = v - 1)",
                "VALID" if m.theorem_2_2_edge_formula else "TIDAK",
                f"{m.edge_count} == {m.vertex_count - 1}",
            )
            tm_table.add_row("Height / Max Level (l_max)", str(m.max_level), "= Panjang LMIS")
            tm_table.add_row("Eccentricity Root E(root)", str(m.root_eccentricity), "max d(root, v_i)")
            tm_table.add_row("Leaf (Simpul Ujung)", str(m.leaf_count), "Simpul tanpa anak")
            tm_table.add_row("Pendant Vertex (d = 1)", str(m.pendant_vertex_count), "Berderajat 1")
            tm_table.add_row(
                "Cut Vertex (Teorema 2-5)", str(m.cut_vertex_count), "Vertex dengan d(v) > 1"
            )
            console.print(tm_table)

        if show_dp and result.dp_table:
            dp_tbl = Table(title="Tabel Dynamic Programming O(n^2)")
            dp_tbl.add_column("Idx", justify="right")
            dp_tbl.add_column("Nilai", justify="right", style="bold")
            dp_tbl.add_column("dp[i]", justify="right", style="green")
            dp_tbl.add_column("Predecessor Optimal", style="cyan")
            dp_tbl.add_column("Jml Path", justify="right")
            for row in result.dp_table[:40]:
                pred_str = ", ".join(str(p) for p in row.predecessors) if row.predecessors else "-"
                dp_tbl.add_row(
                    str(row.index),
                    format_number(row.value),
                    str(row.dp_length),
                    pred_str,
                    str(row.path_count),
                )
            console.print(dp_tbl)

        for note in result.notes:
            console.print(f"[yellow]Catatan:[/yellow] {note}")

        if show_ascii and result.tree_root is not None:
            console.print(
                Panel(
                    Text(render_ascii_tree(result.tree_root)),
                    title="Visualisasi LMIS Tree (★ = jalur LMIS optimal)",
                    border_style="green",
                )
            )
    else:
        print(format_report_text(result, include_tree_ascii=show_ascii))


def _print_comparison(sequence: List[Number], strict: bool) -> None:
    comp = compare_algorithms(sequence, strict=strict)
    if _HAS_RICH and console is not None:
        tbl = Table(title="Perbandingan & Cross-Validation 3 Algoritma LMIS")
        tbl.add_column("Algoritma", style="bold")
        tbl.add_column("Kompleksitas", style="cyan")
        tbl.add_column("Panjang LMIS", justify="right", style="green")
        tbl.add_column("Solusi Ditemukan", justify="right")
        tbl.add_column("Waktu (ms)", justify="right", style="magenta")
        tbl.add_column("Info Tambahan", style="dim")
        for row in comp["summary"]:  # type: ignore[index]
            tbl.add_row(
                str(row["algorithm"]),
                str(row["complexity"]),
                str(row["length"]),
                str(row["solutions_found"]),
                f"{row['elapsed_ms']:.4f}",
                str(row["extra"]),
            )
        console.print(tbl)
        status = "[bold green]KONSISTEN ✓[/bold green]" if comp["consistent"] else "[bold red]TIDAK KONSISTEN ✗[/bold red]"
        console.print(f"Status Validasi Silang: {status}")
    else:
        print("\n--- Perbandingan 3 Algoritma ---")
        for row in comp["summary"]:  # type: ignore[index]
            print(
                f"  {row['algorithm']:34s} | {row['complexity']:18s} | len={row['length']} | "
                f"sol={row['solutions_found']} | {row['elapsed_ms']:.4f} ms | {row['extra']}"
            )
        print(f"Validasi Silang: {'KONSISTEN' if comp['consistent'] else 'TIDAK KONSISTEN'}")


def _solve_by_mode(sequence: List[Number], mode: str, strict: bool) -> LMISResult:
    if mode == "tree":
        return solve_tree(sequence, strict=strict)
    if mode == "dp":
        return solve_dp(sequence, strict=strict)
    if mode == "bs":
        return solve_binary_search(sequence, strict=strict)
    raise ValueError(f"Mode algoritma tidak dikenal: {mode}")


def interactive_loop() -> None:
    """Menu interaktif yang mudah digunakan untuk demonstrasi & eksplorasi."""
    _print_header()
    current_seq: List[Number] = list(PRESETS["slide3"]["sequence"])  # type: ignore[arg-type]
    strict: bool = True
    last_result: Optional[LMISResult] = None

    while True:
        mode_text = "Strictly Increasing (<)" if strict else "Non-Decreasing (<=)"
        seq_str = ", ".join(format_number(x) for x in current_seq[:20])
        if len(current_seq) > 20:
            seq_str += f", ... (n={len(current_seq)})"

        print(f"\nUrutan aktif (n={len(current_seq)}): [{seq_str}]")
        print(f"Mode aktif  : {mode_text}")
        print(
            "\nPilih Menu:\n"
            "  1. Selesaikan LMIS (Tree Search — Slide 3) + Pohon ASCII\n"
            "  2. Selesaikan LMIS (Dynamic Programming O(n^2)) + Tabel DP\n"
            "  3. Selesaikan LMIS (Binary Search O(n log n))\n"
            "  4. Bandingkan & Validasi Silang Ketiga Algoritma\n"
            "  5. Input Urutan Manual\n"
            "  6. Pilih Preset Contoh (termasuk Slide 3)\n"
            "  7. Generate Urutan Acak\n"
            "  8. Impor Urutan dari File (.txt / .csv)\n"
            "  9. Ganti Mode (Strict '<' <-> Non-Decreasing '<=')\n"
            " 10. Ekspor Hasil (.txt / .json / .csv / .svg)\n"
            " 11. Buka Web Visualizer Interaktif\n"
            "  0. Keluar"
        )
        choice = input("\nPilihan [0-11]: ").strip()

        if choice == "0":
            print("Terima kasih! Semoga presentasi Minggu ke-7 sukses.")
            break
        elif choice == "1":
            last_result = solve_tree(current_seq, strict=strict)
            _print_result(last_result, show_ascii=True)
        elif choice == "2":
            last_result = solve_dp(current_seq, strict=strict)
            _print_result(last_result, show_dp=True)
        elif choice == "3":
            last_result = solve_binary_search(current_seq, strict=strict)
            _print_result(last_result)
        elif choice == "4":
            _print_comparison(current_seq, strict=strict)
        elif choice == "5":
            raw = input("Masukkan urutan bilangan (pisahkan koma/spasi): ")
            try:
                current_seq = parse_sequence(raw)
                print(f"Berhasil memuat {len(current_seq)} bilangan.")
            except ValueError as err:
                print(f"Input tidak valid: {err}")
        elif choice == "6":
            keys = list(PRESETS.keys())
            for i, key in enumerate(keys, 1):
                p = PRESETS[key]
                print(f"  {i}. {p['name']} -> {p['sequence']}")
            pick = input(f"Pilih preset [1-{len(keys)}]: ").strip()
            if pick.isdigit() and 1 <= int(pick) <= len(keys):
                chosen = PRESETS[keys[int(pick) - 1]]
                current_seq = list(chosen["sequence"])  # type: ignore[arg-type]
                print(f"Preset '{chosen['name']}' dimuat.")
            else:
                print("Pilihan preset tidak valid.")
        elif choice == "7":
            try:
                length = int(input("Panjang urutan (default 10): ").strip() or "10")
                low = int(input("Nilai minimum (default 0): ").strip() or "0")
                high = int(input("Nilai maksimum (default 20): ").strip() or "20")
                pat = input("Pola [random/increasing/decreasing/nearly_sorted/duplicates] (default random): ").strip() or "random"
                current_seq = generate_random_sequence(length=length, low=low, high=high, pattern=pat)
                print(f"Urutan acak berhasil dibuat: {current_seq[:20]}")
            except ValueError as err:
                print(f"Gagal membuat urutan acak: {err}")
        elif choice == "8":
            fpath = input("Path file (.txt / .csv, contoh sample_data.csv): ").strip()
            try:
                current_seq = load_sequence_from_file(fpath)
                print(f"Berhasil mengimpor {len(current_seq)} bilangan dari {fpath}.")
            except Exception as err:
                print(f"Gagal membaca file: {err}")
        elif choice == "9":
            strict = not strict
            print(f"Mode diubah menjadi: {'Strictly Increasing (<)' if strict else 'Non-Decreasing (<=)'}")
        elif choice == "10":
            if last_result is None:
                last_result = solve_tree(current_seq, strict=strict)
            out_path = input("Nama file output (.txt / .json / .csv / .svg, default lmis_output.txt): ").strip() or "lmis_output.txt"
            try:
                saved = export_result(last_result, out_path)
                print(f"Hasil berhasil diekspor ke: {saved.resolve()}")
            except Exception as err:
                print(f"Gagal ekspor: {err}")
        elif choice == "11":
            from server import run_server

            run_server(port=8080, open_browser=True)
        else:
            print("Pilihan tidak dikenali. Silakan masukkan angka 0-11.")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="LMIS Solver (Largest Monotonically Increasing Subsequence) - Tugas Praktikum 1 Teori Graph"
    )
    parser.add_argument("-i", "--input", type=str, help="Urutan bilangan, misal: '4, 1, 13, 7, 0, 2, 8, 11, 3'")
    parser.add_argument("-p", "--preset", choices=list(PRESETS.keys()), help="Gunakan preset contoh bawaan")
    parser.add_argument("-f", "--file", type=str, help="Impor urutan dari file .txt atau .csv")
    parser.add_argument("--random", type=int, metavar="N", help="Generate N bilangan acak")
    parser.add_argument("--low", type=int, default=0, help="Batas bawah untuk --random (default: 0)")
    parser.add_argument("--high", type=int, default=20, help="Batas atas untuk --random (default: 20)")
    parser.add_argument("--seed", type=int, default=None, help="Seed acak untuk --random")
    parser.add_argument(
        "-m",
        "--mode",
        choices=["tree", "dp", "bs"],
        default="tree",
        help="Algoritma: tree (Slide 3), dp (O(n^2)), bs (O(n log n))",
    )
    parser.add_argument(
        "--non-decreasing",
        action="store_true",
        help="Gunakan mode Non-Decreasing (<=) menggantikan Strictly Increasing (<)",
    )
    parser.add_argument("--ascii", action="store_true", help="Tampilkan visualisasi pohon ASCII")
    parser.add_argument("--dp-table", action="store_true", help="Tampilkan tabel DP (khusus mode dp)")
    parser.add_argument("--compare", action="store_true", help="Bandingkan ketiga algoritma sekaligus")
    parser.add_argument("--export", type=str, help="Ekspor hasil ke file (.txt, .json, .csv, .svg)")
    parser.add_argument("--serve", action="store_true", help="Jalankan Web Visualizer interaktif")
    parser.add_argument("--port", type=int, default=8080, help="Port untuk --serve (default: 8080)")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    if args.serve:
        from server import run_server

        run_server(port=args.port, open_browser=False)
        return 0

    has_direct_input = any([args.input is not None, args.preset is not None, args.file is not None, args.random is not None])
    if not has_direct_input:
        interactive_loop()
        return 0

    _print_header()
    strict = not args.non_decreasing

    if args.input is not None:
        seq = parse_sequence(args.input)
    elif args.preset is not None:
        seq = list(PRESETS[args.preset]["sequence"])  # type: ignore[arg-type]
    elif args.file is not None:
        seq = load_sequence_from_file(args.file)
    else:
        seq = generate_random_sequence(length=args.random, low=args.low, high=args.high, seed=args.seed)

    result = _solve_by_mode(seq, mode=args.mode, strict=strict)
    _print_result(result, show_ascii=args.ascii, show_dp=args.dp_table)

    if args.compare:
        _print_comparison(seq, strict=strict)

    if args.export:
        saved = export_result(result, args.export)
        print(f"\nHasil berhasil diekspor ke: {Path(saved).resolve()}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
