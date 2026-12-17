# Why-FI

**Sistem Pakar Diagnosis Awal Gangguan Koneksi Wi-Fi Menggunakan Metode Forward Chaining**  
UAS Kecerdasan Buatan (JFF31). Versi 1.4 hasil audit mendalam logic, UI/UX, dan referensi di atas v1.3.2.

## Menjalankan pada Windows

1. Ekstrak ZIP hingga terlihat `app.py`, `run.bat`, `knowledge/`, dan `static/`.
2. Pastikan Python 3.10 atau lebih baru sudah terpasang. Jika belum, instal dari https://www.python.org/downloads/ dan centang Add Python to PATH.
3. Klik dua kali `run.bat`. Jika browser tidak terbuka, buka `http://127.0.0.1:8765/` secara manual.
4. Pilih keluhan dan ikuti pertanyaan. Tekan Ctrl+C di terminal untuk menghentikan server.

Alternatif melalui terminal dari folder project:

```sh
python app.py
# atau pada Windows: py -3 app.py
```

Jika port 8765 sedang digunakan: `python app.py --port 8766`.
Tidak perlu pip install, Flask, npm, akun, API AI, internet, atau database. Server hanya mendengarkan alamat loopback. Browser perlu JavaScript. Internet diperlukan hanya untuk membuka sumber eksternal dan melakukan pemeriksaan jaringan nyata; simulasi kasus berjalan offline.

## Penggunaan

- **Beranda:** pilih keluhan atau mulai pemeriksaan umum.
- **Konsultasi:** pertanyaan adaptif berdasarkan jawaban; buka panduan jika belum tahu. Pilih belum tahu tiga jenis jika pemeriksaan tidak dapat dilakukan. Opsi Ya tapi ragu dan Tidak tapi ragu hanya muncul pada fakta ambigu F08, F09, F10.
- **Hasil:** semua kandidat diagnosis CF minimal 35 persen berperingkat dengan persen, label bukti, fakta pendukung dan premis jalur lain yang tidak terpenuhi, saran tiap kandidat, kesimpulan antara, jejak aturan HOW beserta hitungan CF, sumber, dan fakta yang masih kurang. Ubah jawaban atau ulangi untuk mengevaluasi kembali.
- **Basis pengetahuan:** tabel semua fakta, aturan, kesimpulan, metode, dan referensi.
- **Mode input lengkap** pada konsultasi: isi fakta sesuai kasus spontan dosen, atau pilih salah satu dari enam skenario. Klik Jalankan inferensi. Contoh kasus tidak menjalankan diagnosis hardcoded; semuanya melalui API dan engine yang sama.

## Algoritma

Fakta Y/N dan YR/NR (khusus fakta ambigu) menjadi literal arah Y/N dengan CF sesuai jawaban; U/C/A dan fakta belum diisi tidak masuk memori kerja. Rule diaktifkan hanya bila seluruh premis cocok. Pilih rule dengan premis terbanyak, lalu ID terkecil. Tambahkan kesimpulan dan catat aturan; ulangi sampai tidak ada aturan aktif yang belum diproses. Setiap rule dipicu sekali. HOW menelusuri semua jalur pendukung diagnosis dan hitungan CF. CF fakta yakin 1,0, ragu 0,7 hanya fakta ambigu, belum tahu 0; CF aturan 0,70 sampai 0,95 dari kekhususan bukti; kontribusi premis terlemah kali CF aturan; gabungan searah CF1 + CF2 x (1 - CF1). Detail di docs/CF_SELEKTIF.md. Tidak ada rule domain yang ditulis sebagai if-else pada engine. Pertanyaan adaptif didefinisikan dalam JSON terpisah, tidak menentukan diagnosis.

Contoh: F05=Y, F11=N, F12=Y, F14=N → R12 menghasilkan I04 → R15 menghasilkan K04. Jika F12 tidak diketahui, R15 tidak dipicu. Jika browser alternatif dan jaringan lain juga gagal, R17 dapat memberi dukungan K04; jika semua pemeriksaan pembanding tidak tersedia, I04 adalah temuan sementara.

## Struktur

- `app.py`: server HTTP lokal dan API.
- `engine.py`: validasi skema, input, forward chaining, specificity, HOW dan seleksi pertanyaan.
- `knowledge/`: facts, rules, conclusions, sources, constraints, flows dalam JSON.
- `static/`: HTML, CSS, JavaScript, ikon SVG asli.
- `tests/cases.json`: enam kasus utama, ekspektasi dan sumber.
- `tests/test_engine.py`: uji unit, cakupan semua rule dan navigasi.
- `docs/`: matriks rule, hasil uji, batasan, referensi desain, panduan demo.

## Uji

```sh
python -m unittest discover -s tests -v
```

50 metode unittest lulus pada v1.4. Enam kasus utama mempertahankan CF v1.2 dan 17 rule tercakup. Sebanyak 32.143 vektor yang sesuai kondisi percabangan dibandingkan dengan evaluator independen, serta 343 kombinasi fakta ambigu; 32.768 vektor biner semuanya invalid dan hanya menguji constraint. Sebanyak 24 pemeriksaan HTTP dan 19 pemeriksaan Chromium melalui harness lulus. Baca `docs/QA.md` dan log aktual; ini bukan pengukuran akurasi dunia nyata. Navigasi localhost Chromium terblokir; harness menggunakan HTML/CSS/JS asli dan fetch bridge ke API lokal nyata. Uji langsung Windows, HP fisik, CSP browser, offline, dan produksi masih diperlukan.

## Batasan dan integritas

Why-FI tidak memindai, mengubah pengaturan, atau memperbaiki jaringan secara otomatis. Keluaran merupakan indikasi awal dari jawaban pengguna, bukan bukti kerusakan perangkat atau ISP. Pengujian dilakukan pada skenario sintetis; validasi kasus lapangan dan pemeriksaan sumber oleh kelompok masih diperlukan. Ruang lingkup Wi-Fi Windows yang terlihat, tidak mencakup jaringan tersembunyi, autentikasi enterprise, diagnosis protokol, dan kerusakan fisik. Jawaban harus merujuk pada pemeriksaan yang sama, bukan mencampur kondisi sebelum dan sesudah perbaikan.

AI generatif membantu perancangan basis aturan, implementasi kode, dokumentasi dan pengujian. Sumber domain tercatat di `knowledge/sources.json` dan setiap rule memiliki daftar sumber. Kode dan desain diimplementasikan khusus Why-FI, tanpa menyalin template eksternal; referensi Anti-Slop dan aksesibilitas tercatat di `docs/DESIGN.md`. Python standard library dan browser digunakan tanpa pustaka eksternal. Nama kelompok dan anggota lain belum diketahui.

## Deploy Vercel

Repo ini dapat dideploy sebagai proyek Vercel Python. `vercel.json` mengarahkan halaman dan aset ke `static/`, sedangkan `api/index.py` melayani `/api/knowledge` dan `/api/infer` dengan engine yang sama seperti server lokal.

## Catatan v1.3

15 fakta, 17 aturan, 4 temuan antara, 5 kesimpulan akhir, 6 sumber dan bobot CF tidak berubah. Empat constraint yang menganggap sinyal tidak lemah berkontradiksi dengan hasil uji jarak/kestabilan dihapus (43 menjadi 39); gating pertanyaan tetap menjaga efisiensi. Peringkat teratas yang kurang dari 50% bukan diagnosis utama. Simulasi menggunakan pilihan ragu dan penundaan, menguji perubahan kandidat, kelas bukti, saran, status dan CF teratas. Karena itu T02 masih K02 89,64%, tetapi konsultasi dapat menawarkan F08 untuk kemungkinan sinyal. `docs/CHANGELOG_V1.3.md` merinci perubahan dan batasan.


## Pembaruan v1.3.1

Rincian hasil terbuka secara default, kode I01 diperjelas, timeline riwayat input ditampilkan, dan cetak PDF memuat laporan lengkap step by step. Lihat `docs/CHANGELOG_V1.3.1.md`.

## Pembaruan v1.3.2

Tombol Cetak / simpan PDF lengkap pada halaman hasil normal kini hanya muncul satu kali, di baris aksi bawah bersama Periksa / ubah jawaban, Pemeriksaan baru, dan Ekspor ringkasan JSON. Duplikat pada kartu Perjalanan pemeriksaan dihapus. Isi laporan PDF lengkap tidak berubah. Lihat `docs/CHANGELOG_V1.3.2.md`.

## Pembaruan v1.4 (audit mendalam)

- Relevansi fakta belum dicek yang hanya menentukan secara bersama kini tetap tercatat sebagai bukti yang masih diperlukan, misalnya F12, F14, dan F15 sesudah F13 dijawab Ya.
- Constraint prasyarat transitif: fakta hilir yang sudah dijawab tidak lagi mengabaikan prasyarat hulu yang tidak terpenuhi atau tidak berlaku.
- Relevansi tidak bisa dicek dan tidak berlaku dihitung bersama, alasan berhenti menyebutnya terang.
- Rute POST Vercel disamakan dengan handler lokal, Content-Type JSON diwajibkan, metode lain ditolak 405.
- Sumber S07 Microsoft Edge ditambahkan untuk R14, R07 dan R10 diperkuat sumbernya. Sumber aktif 7: 6 Microsoft Support dan 1 Google Chrome Help.
- Hasil ditata ulang: diagnosis di depan, timeline sesudahnya, pembuktian aturan penuh satu kali pada HOW, jejak ringkas, PDF kesimpulan di awal.
- Target sentuh 44px, breakpoint tablet 980px, aksi hasil grid, ekspor data JSON lengkap.
- Detail temuan dan checklist brief di `docs/AUDIT_V1.4.md`, perubahan di `docs/CHANGELOG_V1.4.md`.
