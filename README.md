# LMIS Solver — Tugas Praktikum 1 Teori Graph (EF234304)

Implementasi program lengkap untuk menyelesaikan permasalahan **Largest Monotonically Increasing Subsequence (LMIS)** berdasarkan materi kuliah **Teori Graph — Pertemuan III: Tree (`TG 02 Tree`, Halaman 3 & Halaman 17)**, Departemen Teknik Informatika ITS.

---

## 1. Landasan Teori Graph (dari `TG 02 Tree`)

Sesuai materi **TG 02 Tree**, sebuah *tree* adalah *connected acyclic graph*. Pada **Halaman 3**, permasalahan mencari *Largest Monotonically Increasing Subsequence* dari urutan bilangan $A = (a_0, a_1, \dots, a_{n-1})$ dimodelkan ke dalam sebuah **Rooted Tree**:

1. **Dummy Root ($\emptyset$)** diletakkan pada **level 0**.
2. **Anak-anak Root (level 1)** adalah seluruh elemen urutan $a_0, a_1, \dots, a_{n-1}$.
3. Untuk setiap simpul yang merepresentasikan $a_i$, anak-anaknya adalah seluruh elemen $a_j$ dengan $j > i$ yang memenuhi:
   - $a_j > a_i$ untuk mode **Strictly Increasing** (standar pada Slide 3), atau
   - $a_j \ge a_i$ untuk mode **Non-Decreasing** (opsi fleksibilitas tambahan).
4. Setiap lintasan dari root menuju simpul manapun membentuk sebuah *monotonically increasing subsequence*, sehingga **LMIS adalah lintasan terpanjang (height / $l_{\max}$) dari root ke simpul daun**.

Program ini juga memverifikasi teorema-teorema pada `TG 02 Tree` secara otomatis pada pohon yang terbentuk:
- **Teorema 2-1**: Setiap pasang vertex pada tree terhubung oleh sebuah *path* yang unik.
- **Teorema 2-2**: Jumlah edge memenuhi $\varepsilon = v - 1$.
- **Eccentricity Root**: $E(\text{root}) = \max d(\text{root}, v_i) = l_{\max} = \text{panjang LMIS}$.
- **Teorema 2-5**: Vertex $v$ pada tree adalah *cut vertex* jika dan hanya jika derajat $d(v) > 1$.

### Verifikasi Contoh Resmi Slide 3 (`4, 1, 13, 7, 0, 2, 8, 11, 3`)
- **Panjang LMIS ($l_{\max}$)**: `4`
- **Seluruh 4 solusi LMIS optimal**:
  1. `[4, 7, 8, 11]` (indeks: `0, 3, 6, 7`)
  2. `[1, 7, 8, 11]` (indeks: `1, 3, 6, 7`)
  3. `[1, 2, 8, 11]` (indeks: `1, 5, 6, 7`)
  4. `[0, 2, 8, 11]` (indeks: `4, 5, 6, 7`)

> **Catatan Kritis untuk Presentasi Minggu ke-7:**
> Pada gambar ilustrasi di Slide 3 (`TG 02 Tree`), cabang `0 → 2 → 8` belum memiliki anak `11`, sementara cabang `7 → 8 → 11` tergambar memiliki anak `11` tambahan (pergeseran posisi gambar 1 simpul). Algoritma pada program ini merekonstruksi pohon yang akurat secara matematis sehingga keempat solusi optimal — termasuk `[0, 2, 8, 11]` — ditemukan dengan tepat.

---

## 2. Fitur Utama (Kebenaran & Fleksibilitas)

- **3 Algoritma dengan Validasi Silang (*Cross-Validation*)**:
  1. **Tree-Based Search (Slide 3)** — membangun *rooted tree* eksplisit + analisis properti/teorema tree ($O(2^n)$ *worst-case*, dilengkapi *safety node cap*).
  2. **Dynamic Programming / DAG Longest Path** — $O(n^2)$, menghitung total semua solusi optimal secara eksak dan menampilkan tabel `dp[i]`.
  3. **Patience Sorting / Binary Search** — $O(n \log n)$, mampu memproses ribuan bilangan secara instan.
- **Interactive Web Visualizer (Tanpa Dependensi Eksternal)**:
  - Visualisasi pohon **SVG interaktif** (Zoom, Pan, Fit to Screen).
  - **Animasi pembentukan pohon langkah demi langkah** (*Play / Pause / Step / Speed*).
  - **Hover tooltip** pada setiap simpul (nilai, indeks, level $l_i$, status pendant/cut vertex, dan *unique path* Teorema 2-1).
  - Klik *chip* solusi untuk menyorot satu jalur LMIS spesifik atau semua jalur LMIS sekaligus.
  - Bekerja baik melalui server Python (`server.py`) maupun langsung membuka `web/index.html` di browser.
- **CLI Interaktif & Flag Otomatis (`cli.py`)**:
  - Input manual fleksibel (pisah koma/spasi/newline, bilangan bulat, negatif, dan desimal).
  - 6 preset bawaan (termasuk contoh Slide 3), generator acak berbagai pola, serta impor dari file `.txt`/`.csv`.
  - Toggle mode **Strictly Increasing (`<`)** vs **Non-Decreasing (`<=`)**.
  - Ekspor hasil ke **`.txt`**, **`.json`**, **`.csv`**, dan diagram **`.svg`**.

---

## 3. Cara Menjalankan Program

Masuk ke folder `Prak/lmis_solver`:

```bash
cd Prak/lmis_solver
```

### A. Menjalankan Web Visualizer Interaktif (Direkomendasikan saat Presentasi)
```bash
python3 server.py
```
Lalu buka `http://127.0.0.1:8080` di browser (atau buka langsung `web/index.html` secara offline).

### B. Menjalankan CLI Interaktif
```bash
python3 cli.py
```

### C. Menjalankan CLI Langsung (One-liner)
```bash
# Contoh Slide 3 + Pohon ASCII + Perbandingan 3 Algoritma
python3 cli.py --preset slide3 --ascii --compare

# Input manual + ekspor SVG
python3 cli.py --input "4, 1, 13, 7, 0, 2, 8, 11, 3" --export lmis_slide3.svg

# Impor dari file CSV + mode non-decreasing
python3 cli.py --file sample_data.csv --compare

# Uji bilangan acak
python3 cli.py --random 12 --low -5 --high 20 --compare
```

### D. Menjalankan Unit Test
```bash
python3 -m unittest test_lmis.py -v
```

---

## 4. Struktur File

- `lmis_engine.py` — Mesin inti algoritma LMIS (Tree, DP, Binary Search), metrik & teorema Tree, parser, generator, dan eksportir TXT/JSON/CSV/SVG.
- `cli.py` — Antarmuka terminal interaktif dan CLI berbasis argumen.
- `server.py` — Server HTTP lokal (pure Python stdlib, tanpa `pip install`).
- `web/index.html` — Aplikasi Web Visualizer interaktif dengan animasi pohon SVG.
- `test_lmis.py` — Unit test otomatis (Slide 3, teorema Tree, edge cases, fuzz testing 40 seed, skala besar, I/O, dan API).
- `sample_data.csv` — Contoh file dataset CSV berisi urutan Slide 3.
