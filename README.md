# LMIS Solver - Tugas Praktikum 1 Teori Graph (EF234304)

Program CLI untuk mencari **Largest Monotonically Increasing Subsequence (LMIS)** dengan pendekatan **Rooted Tree** sesuai materi `TG 02 Tree`.

## 1. Ide Utama

Dari urutan $A = (a_0, a_1, \dots, a_{n-1})$ dibangun sebuah rooted tree:

1. **Dummy root** di level 0.
2. **Anak root** (level 1) adalah semua elemen $a_0, \dots, a_{n-1}$.
3. **Anak dari simpul $a_i$** adalah semua $a_j$ dengan $j > i$ dan $a_i < a_j$
   (atau $a_i \le a_j$ untuk mode non-decreasing).
4. Setiap lintasan dari root adalah subsequence yang naik, jadi **LMIS = lintasan terpanjang = height pohon ($l_{\max}$)**.

Contoh `4, 1, 13, 7, 0, 2, 8, 11, 3` menghasilkan panjang LMIS 4 dengan 4 solusi:
`[4, 7, 8, 11]`, `[1, 7, 8, 11]`, `[1, 2, 8, 11]`, `[0, 2, 8, 11]`.

Program juga menampilkan properti pohon yang terbentuk: jumlah vertex $v$, edge $e$ (Teorema 2-2: $e = v - 1$), height, leaf, pendant vertex, dan cut vertex (Teorema 2-5: $d(v) > 1$).

## 2. Tiga Algoritma

| Algoritma | Kompleksitas | Kegunaan |
|---|---|---|
| Tree-Based Search | $O(2^n)$ terburuk | Algoritma utama sesuai materi; dibatasi 10.000 simpul |
| Dynamic Programming | $O(n^2)$ | Menghitung semua solusi dan jumlahnya secara eksak |
| Binary Search | $O(n \log n)$ | Satu solusi, cepat untuk input sangat panjang |

DP dan Binary Search dipakai untuk memeriksa (validasi silang) bahwa hasil Tree-Based Search benar.

## 3. Cara Menjalankan

Butuh Python 3.8+, tanpa library tambahan.

```bash
# Menu interaktif
python cli.py

# Input langsung + pohon ASCII + perbandingan 3 algoritma
python cli.py --input "4, 1, 13, 7, 0, 2, 8, 11, 3" --ascii --compare

# Dari file, pakai DP, tampilkan tabel DP
python cli.py --file sample_data.csv --mode dp --dp-table

# Mode non-decreasing (<=)
python cli.py --input "3 1 2 2 4 2 5" --non-decreasing --ascii

# Bilangan acak, lalu simpan hasil
python cli.py --random 12 --low -5 --high 20 --compare --export hasil.json

# Unit test
python -m unittest test_lmis -v
```

Semua opsi: `python cli.py --help`.

## 4. Struktur File

- `lmis_engine.py`: input (parser, file, acak), ketiga algoritma, properti tree, dan output (laporan, pohon ASCII, ekspor .txt/.json/.csv).
- `cli.py`: mode argumen dan menu interaktif.
- `test_lmis.py`: unit test, termasuk pencocokan dengan brute force $2^n$.
- `sample_data.csv`: contoh input.
