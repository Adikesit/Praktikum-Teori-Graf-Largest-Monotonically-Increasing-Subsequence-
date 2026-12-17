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

---

# Knight's Tour - Tugas Praktikum Teori Graph (EF234304)

Program CLI yang menjalankan bidak kuda mengunjungi semua kotak papan catur 8x8 tepat satu kali:

- **Open tour**: berakhir di sembarang kotak.
- **Closed tour**: berakhir di kotak yang menyerang kotak awal, sehingga kuda bisa langsung kembali ke awal.

![Contoh rute open tour dari a8](rute.svg)

## 1. Model Graf

- **Vertex**: setiap kotak papan (64 vertex).
- **Edge**: dua kotak yang bisa dilompati kuda dalam satu langkah (pola L).
- **Open tour** = **Hamiltonian path**, yaitu lintasan yang melewati setiap vertex tepat sekali.
- **Closed tour** = **Hamiltonian cycle**, yaitu Hamiltonian path yang vertex terakhirnya bertetangga dengan vertex awal.

Graf kuda bersifat **bipartit**: setiap langkah kuda selalu berpindah warna kotak. Akibatnya:

- Pada papan dengan jumlah kotak ganjil (5x5, 7x7), closed tour mustahil.
- Pada papan seperti itu, open tour hanya bisa dimulai dari warna yang jumlahnya lebih banyak.

## 2. Algoritma

**DFS backtracking + aturan Warnsdorff**:

1. Mulai dari kotak awal, tandai sebagai sudah dikunjungi.
2. Dari kotak sekarang, daftar semua langkah kuda ke kotak yang belum dikunjungi.
3. **Warnsdorff**: urutkan kandidat dari yang punya **jalan keluar paling sedikit**. Kotak yang "sempit" didahulukan supaya tidak terjebak di akhir.
4. Coba kandidat satu per satu secara rekursif. Kalau buntu, mundur (*backtrack*) dan coba kandidat berikutnya.
5. Selesai jika semua kotak sudah dikunjungi. Untuk closed tour, kotak terakhir juga harus bertetangga dengan kotak awal.

Untuk closed tour, program mencari cycle dari pojok `a1`, lalu memutar urutannya agar dimulai dari kotak pilihan. Cara ini sah karena cycle tidak punya titik awal, dan pencarian langsung dari beberapa kotak awal bisa backtracking sangat lama.

Setiap hasil diperiksa ulang oleh `is_valid_tour`: semua kotak dikunjungi tepat sekali, setiap langkah adalah langkah kuda, dan (untuk closed tour) kotak terakhir menyerang kotak awal.

## 3. Cara Menjalankan

Butuh Python 3.8+, tanpa library tambahan.

```bash
# Open tour dari a1
python knights_tour.py

# Open tour dari kotak lain + simpan gambar rute
python knights_tour.py --start a8 --svg rute.svg

# Closed tour
python knights_tour.py --start d4 --closed --svg rute_closed.svg

# Papan lebih kecil (1 sampai 8)
python knights_tour.py --size 5 --start a1

# Unit test
python -m unittest test_knights_tour -v
```

Output terminal berisi papan bernomor (langkah ke berapa kuda tiba di tiap kotak), urutan rute, dan status validasi. File `.svg` bisa dibuka di browser. Gambarnya berisi garis rute, titik merah di kotak awal, dan panah di kotak akhir. Pada closed tour ada garis putus-putus merah dari kotak akhir kembali ke kotak awal.

## 4. Struktur File

- `knights_tour.py`: algoritma, validasi, tampilan papan, ekspor SVG, dan CLI.
- `test_knights_tour.py`: unit test, termasuk open dan closed tour dari ke-64 kotak awal.
- `rute.svg`: contoh gambar rute open tour dari a8.
