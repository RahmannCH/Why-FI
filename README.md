<p align="center">
  <img src="docs/readme/readme-banner.svg" alt="Banner Why-FI, sistem pakar diagnosis awal gangguan Wi-Fi" width="100%" />
</p>

<h1 align="center">Why-FI</h1>

<p align="center">
  <strong>Wi-Fi bermasalah? Temukan alasannya.</strong><br>
  <em>Sistem pakar diagnosis awal gangguan koneksi Wi-Fi dengan forward chaining dan certainty factor, lengkap dengan jejak alasan WHY dan HOW.</em>
</p>

<p align="center">
  <a href="https://why-fi-sistempakar.vercel.app/"><strong>Buka Live Demo</strong></a> •
  <a href="#fitur-utama">Fitur</a> •
  <a href="#cara-memakai">Cara Memakai</a> •
  <a href="#menjalankan-lokal">Menjalankan Lokal</a> •
  <a href="#status-dan-batasan">Status dan Batasan</a>
</p>

## Tentang

Why-FI adalah sistem pakar berbasis aturan IF-THEN untuk diagnosis awal gangguan koneksi Wi-Fi, dibuat untuk UAS Kecerdasan Buatan. Pengguna menjawab pertanyaan pemeriksaan bertahap, lalu engine forward chaining menelusuri fakta menuju kandidat penyebab yang berperingkat dengan persen certainty factor, saran tindakan, dan jejak aturan yang bisa diperiksa.

Demo publik berjalan di [why-fi-sistempakar.vercel.app](https://why-fi-sistempakar.vercel.app/). Persen pada hasil adalah derajat keyakinan dari jawaban contoh atau jawaban pengguna, bukan akurasi diagnosis dan bukan peluang kerusakan yang terukur di lapangan.

## Visualisasi

![Beranda Why-FI dengan panel pemeriksaan bertahap](docs/readme/01-home.svg)

*Pintu masuk konsultasi diagnosis awal, dengan pilihan keluhan dan panel pemeriksaan bertahap.*

![Pertanyaan konsultasi Why-FI dengan panel WHY terbuka](docs/readme/02-consultation-why.svg)

*Panel WHY menjelaskan alasan pertanyaan diajukan dan kandidat yang dibedakannya.*

![Skala keyakinan jawaban Why-FI dengan empat pilihan](docs/readme/03-certainty-scale.svg)

*Pada fakta ambigu, tingkat keyakinan jawaban memengaruhi certainty factor.*

![Contoh hasil diagnosis Why-FI untuk jalur sinyal lemah](docs/readme/04-example-result.svg)

*Contoh hasil dari jawaban contoh jalur sinyal lemah. Persen CF adalah keyakinan sistem dari jawaban contoh itu, bukan akurasi diagnosis.*

![Jejak HOW, riwayat pemeriksaan, dan tombol ekspor Why-FI](docs/readme/05-how-history-export.svg)

*Jejak HOW menelusuri aturan dan hitungan CF, diikuti riwayat jawaban contoh serta tombol PDF dan JSON.*

![Basis pengetahuan Why-FI pada tab Aturan](docs/readme/06-knowledge-rules.svg)

*Tab Aturan membuka premis, kesimpulan, CF aturan, alasan, dan sumber untuk diaudit.*

## Fitur Utama

### 1. Konsultasi Bertahap Adaptif

- Pilih keluhan atau mulai pemeriksaan umum dari beranda.
- Pertanyaan berikutnya menyesuaikan jawaban sebelumnya, dengan panduan pemeriksaan bila pengguna belum tahu cara mengeceknya.
- Opsi ragu hanya muncul pada fakta ambigu F08, F09, dan F10, agar keraguan tidak mengaburkan fakta yang seharusnya bisa dipastikan.

### 2. Hasil Berperingkat dengan Bukti

- Kandidat diagnosis dengan certainty factor minimal 35 persen ditampilkan berperingkat.
- Setiap kandidat membawa label bukti, fakta pendukung, premis jalur lain yang tidak terpenuhi, dan saran tindakan.
- Pengguna bisa mengubah jawaban dan mengevaluasi ulang tanpa mulai dari nol.

### 3. Penjelasan WHY dan HOW

- Panel WHY menjelaskan kenapa sebuah pertanyaan diajukan.
- Jejak HOW menelusuri aturan yang terpicu dan hitungan certainty factor-nya.
- Riwayat perjalanan pemeriksaan ditampilkan step by step, dan hasil bisa dicetak sebagai PDF atau diekspor sebagai JSON.

### 4. Basis Pengetahuan Terbuka

- Basis pengetahuan pada audit 26 Desember 2026 terhitung memuat 15 fakta, 17 aturan, 9 kesimpulan, 39 constraint, dan 7 sumber.
- Tab basis pengetahuan menampilkan fakta, aturan, kesimpulan, metode, dan referensi agar logikanya bisa diaudit, bukan kotak hitam.
- Mode input lengkap menerima fakta kasus secara langsung atau enam skenario contoh, dan semuanya melewati engine yang sama, bukan diagnosis hardcoded.

## Cara Memakai

1. Buka [why-fi-sistempakar.vercel.app](https://why-fi-sistempakar.vercel.app/).
2. Pilih keluhan yang paling dekat, atau mulai pemeriksaan umum.
3. Lakukan pemeriksaan yang diminta, lalu jawab sesuai keadaan saat itu. Jangan mencampur kondisi sebelum dan sesudah perbaikan.
4. Buka panel WHY bila ragu kenapa pertanyaan itu penting.
5. Baca kandidat teratas beserta buktinya, ikuti saran pemeriksaannya, lalu ubah jawaban bila keadaan berubah.
6. Cetak PDF atau ekspor JSON bila hasil perlu dilampirkan.

## Algoritma

Fakta jawaban diubah menjadi literal arah ya atau tidak dengan certainty factor sesuai tingkat keyakinan. Jawaban belum tahu tidak masuk memori kerja. Aturan hanya aktif bila seluruh premisnya cocok, dipilih aturan dengan premis terbanyak lalu ID terkecil, kesimpulannya ditambahkan, dan proses berulang sampai tidak ada aturan aktif yang belum diproses. Setiap aturan dipicu sekali.

Certainty factor fakta yakin bernilai 1,0 dan ragu 0,7 khusus fakta ambigu. Certainty factor aturan berada pada rentang 0,70 sampai 0,95 mengikuti kekhususan buktinya. Kontribusi sebuah jalur adalah premis terlemah dikali certainty factor aturan, dan dukungan searah digabungkan dengan rumus CF1 + CF2 x (1 - CF1).

Contoh alur, bukan klaim akurasi: bila perangkat lain juga gagal pada jaringan yang sama dan pemeriksaan pembanding mengarah ke router, engine dapat mengangkat kandidat gangguan router atau ISP dengan jejak aturan yang terlihat pada HOW.

## Teknologi

| Bagian | Teknologi | Kegunaan |
|---|---|---|
| Engine | Python 3.10+ standard library | Validasi, forward chaining, HOW, pilihan pertanyaan |
| Server lokal | Python HTTP server | API dan halaman pada alamat loopback |
| Basis pengetahuan | JSON | Fakta, aturan, kesimpulan, constraint, sumber, alur |
| Antarmuka | HTML, CSS, JavaScript | Konsultasi, hasil, basis pengetahuan, ekspor |
| Deployment | Vercel Python | Demo publik dengan engine yang sama |
| Pengujian | unittest | Uji engine, CF, audit, dan kontrak UI |

Tidak ada dependensi eksternal. File `requirements.txt` hanya mencatat kebutuhan Python standard library.

## Arsitektur

```text
Jawaban pengguna
  -> API konsultasi atau inferensi
  -> engine.py memvalidasi fakta dan menjalankan forward chaining
  -> knowledge/ menyediakan fakta, aturan, kesimpulan, constraint, sumber
  -> hasil berperingkat, WHY, HOW, riwayat, PDF, dan JSON
```

Server lokal dan deployment Vercel memakai engine yang sama, jadi perilaku diagnosisnya tidak bercabang.

## Struktur Direktori

```text
Why-FI/
├── app.py          # Server HTTP lokal dan API
├── engine.py       # Forward chaining, CF, HOW, pilihan pertanyaan
├── run.bat         # Peluncur Windows
├── api/            # Route Vercel
├── knowledge/      # Fakta, aturan, kesimpulan, constraint, sumber, alur
├── static/         # HTML, CSS, JavaScript, ikon
├── tests/          # Kasus contoh dan uji unittest
├── docs/           # Matriks aturan, QA, batasan, changelog
├── requirements.txt
├── vercel.json
└── README.md
```

## Menjalankan Lokal

### Windows

1. Pastikan Python 3.10 atau lebih baru terpasang dan masuk PATH.
2. Klik dua kali `run.bat`.
3. Bila browser tidak terbuka, buka `http://127.0.0.1:8765/` secara manual.
4. Tekan Ctrl+C di terminal untuk menghentikan server.

### Terminal

```bash
git clone https://github.com/RahmannCH/Why-FI.git
cd Why-FI
python app.py
```

Bila port 8765 dipakai, jalankan `python app.py --port 8766`. Tidak perlu pip install, akun, API AI, database, atau internet untuk simulasi kasus. Internet hanya dibutuhkan untuk membuka sumber eksternal dan pemeriksaan jaringan nyata.

### Test

```bash
python -m unittest discover -s tests -v
```

README versi 1.4 mencatat 50 metode unittest lulus dan cakupan 17 aturan pada pengujian skenario sintetis. Itu bukti konsistensi engine, bukan pengukuran akurasi dunia nyata. Hasil test belum dijalankan ulang pada audit README ini.

## Status dan Batasan

- Demo publik berjalan di Vercel pada domain why-fi-sistempakar.vercel.app.
- Why-FI tidak memindai jaringan, tidak mengubah pengaturan, dan tidak memperbaiki koneksi secara otomatis. Keluarannya indikasi awal dari jawaban pengguna, bukan pengganti teknisi dan bukan bukti kerusakan perangkat atau ISP.
- Ruang lingkupnya Wi-Fi yang terlihat pada konteks Windows. Jaringan tersembunyi, autentikasi enterprise, diagnosis protokol, dan kerusakan fisik di luar cakupan.
- Pengujian memakai skenario sintetis. Validasi kasus lapangan dan pemeriksaan sumber oleh pakar masih diperlukan.
- Uji langsung pada Windows, HP fisik, dan produksi secara menyeluruh masih menjadi pekerjaan verifikasi lanjutan.
- AI generatif membantu perancangan basis aturan, implementasi, dokumentasi, dan pengujian proyek akademik ini. Sumber domain tercatat pada `knowledge/sources.json`.

## Lisensi

Why-FI adalah proyek kelompok akademik. Lisensi penggunaan ulang belum ditetapkan pada repo ini, jadi jangan menganggapnya MIT sebelum seluruh anggota kelompok menyepakati lisensinya.

## Penutup

Dibuat untuk UAS Kecerdasan Buatan oleh Kelompok 6. Repo dikelola [Rahman CH](https://github.com/RahmannCH).
