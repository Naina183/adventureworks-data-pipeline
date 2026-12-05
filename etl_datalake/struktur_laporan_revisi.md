# Struktur Laporan Final — Project Data Lake & Data Warehouse AdventureWorks

Catatan revisi dari draf awal Rid, berdasarkan cross-check dengan transkrip
kelas (penjelasan dosen) + diagram star schema. Perubahan ditandai [BARU]
atau [DIUBAH]; yang tidak ditandai berarti sudah sesuai draf awal.

---

## 1. Pendahuluan
### 1.1 Latar Belakang Skenario
- Skenario AdventureWorks: perakitan sepeda, online retail, distributor.
- Tiga sumber data: online sales (DB operasional), offline/store sales
  (dianggap hanya tercatat di Excel), customer review dari Twitter/X (dummy).
- [BARU] Sebutkan eksplisit alasan bisnis di balik skenario: perusahaan perlu
  data historis (DWH) untuk forecast/perencanaan produksi, ditambah sinyal
  *near real-time* dari sosial media untuk menangkap perubahan permintaan
  pasar yang tidak terlihat dari data historis saja — ini benang merah yang
  dosen tekankan di awal sesi sebagai motivasi proyek, bukan cuma "tugas".

### 1.2 Tujuan
- Sesuai draf awal kamu, tidak ada perubahan.

---

## 2. Metodologi
### 2.1 Alur Perumusan Star Schema
1. Penentuan Granularitas
2. Perumusan Dimension Table
3. Perumusan Fact Table
4. Pembuatan Star Schema
(Tidak ada perubahan — strukturnya sudah tepat.)

### 2.2 Alur Pembuatan Data Warehouse
#### 2.2.1 Data Lake [DIUBAH — pakai istilah resmi]
Jelaskan 4 tahap proses data lake dengan istilah formal yang dipakai dosen:
- **Ingest**: proses mengambil data dari sumber (Excel, JSON Twitter dummy)
  masuk ke lingkungan data lake.
- **Store (Raw)**: penyimpanan data mentah sesuai bentuk aslinya, terorganisir
  per sumber/jenis file.
- **Prep (Silver → Gold)**: pembersihan & transformasi (silver — filtering,
  drop kolom tak perlu, ubah ke parquet) lalu agregasi/analisis (gold —
  hitung sentimen, ranking, summary).
- **Model**: tahap saat hasil gold dimuat ke data warehouse dalam bentuk star
  schema. Dosen menegaskan bahwa *baru di titik inilah* proses benar-benar
  disebut "modeling" — selama data masih berbentuk file gold/parquet lepas,
  itu masih tahap prep, bukan model.

[BARU] Tambahkan penjelasan staging dalam dua makna berbeda supaya tidak
ambigu saat presentasi/tanya-jawab:
- *Staging dalam konteks data lake*: raw layer (file Excel, file JSON mentah)
  berfungsi sebagai penampung sementara data operasional yang belum
  tersistem — ini menggantikan peran "database operasional" yang dalam
  skenario sengaja dianggap tidak ada untuk sumber offline & Twitter.
- *Staging dalam konteks ETL/DWH* (yang kamu implementasikan sebagai
  `staging.online_sales`): tabel perantara di database yang sama dengan DWH,
  menyimpan extract mentah dari source sebelum ditransformasi jadi fact/dim.
  Ini dipakai khusus untuk online sales karena sumbernya sudah berupa
  database — jadi staging di sini murni untuk memisahkan tahap extract dan
  tahap transform/load, bukan karena kekurangan sistem operasional.

Tegaskan: kedua jenis staging ini **tidak saling menggantikan** — online
sales tetap melalui staging teknis (database) meski tidak melalui data lake,
sedangkan offline/Twitter melalui data lake dulu (yang juga punya peran
"staging" secara konseptual) sebelum akhirnya ikut masuk ke DWH yang sama.

#### 2.2.2 Proses ETL
- Online sales: source DB → staging PostgreSQL → DWH (langsung, tanpa data
  lake, sesuai instruksi dosen bahwa data yang sudah di database operasional
  tidak perlu lewat data lake).
- Offline sales & review: source file → data lake (Ingest→Store→Prep) → gold
  parquet → load ke DWH.
- Jelaskan kalkulasi kolom turunan (gross_sales_amount, discount_amount,
  engagement_count) dan keputusan desain (date_key smart key, PK = natural
  key, dst).

#### 2.2.3 Visualisasi Data Warehouse (Tableau/Power BI)
- Cara koneksi (Import mode), pembuatan relationship fact↔dimension di
  Model view.
- [BARU, opsional tapi disarankan] Sebutkan eksplisit bahwa visualisasi
  **mengakses data warehouse**, bukan langsung ke gold parquet/data lake —
  ini poin yang ditekankan dosen secara spesifik saat membahas output
  ("meskipun mereka mungkin bisa mengakses parquet, tapi mengaksesnya ke
  data warehouse saja").

---

## 3. Hasil
### 3.1 Granularitas
### 3.2 Dimension Table dan Fact Table
### 3.3 Star Schema
(Tidak berubah.)

### 3.4 Data Lake
- Tunjukkan struktur folder raw/silver/gold yang sebenarnya dipakai.
- Tunjukkan contoh isi file di tiap tahap (before/after).

### 3.5 ETL Data Warehouse
- Hasil load: jumlah baris tiap tabel, screenshot query validasi (opsional
  tapi bagus untuk pembuktian: cek jumlah online vs offline tidak tertukar).

### 3.6 Visualisasi Data Warehouse
- Dashboard utama: trend sales online vs offline, top produk by revenue,
  distribusi sentimen per produk.
- [BARU] **Insight gabungan (sesuai permintaan kamu, masuk di sini)**:
  tampilkan visual yang menggabungkan FactSales + FactReview via product_key
  untuk mencari produk dengan sales historis tinggi tapi sentimen terbaru
  menurun — framing-nya sebagai *early warning* untuk perencanaan produksi.
  Ini poin yang **paling ditekankan dosen** sebagai nilai bisnis utama dari
  keseluruhan proyek (bukan cuma soal teknis ETL), jadi sebaiknya diberi
  porsi pembahasan yang cukup, bukan cuma satu chart kecil di akhir.

---

## 4. Kesimpulan
(Tidak berubah dari draf awal — cukup ringkas pencapaian tujuan & insight
utama dari 3.6 di atas.)

## 5. Pembagian Tugas
(Tidak berubah.)

---

## Catatan tambahan (di luar laporan tertulis)
Dosen menyebut dua deliverable lain yang **terpisah dari laporan tertulis**
namun tetap wajib dikumpulkan bersamaan:
- Dokumentasi (ini = laporan yang sedang disusun).
- **Video presentasi** — bentuk terpisah, bukan bagian dari laporan, jadi
  pastikan tidak terlewat sebagai item pengumpulan tersendiri.
