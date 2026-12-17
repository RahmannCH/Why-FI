# Why-FI

**Sistem Pakar Diagnosis Awal Gangguan Koneksi Wi-Fi Menggunakan Metode Forward Chaining**  
UAS Kecerdasan Buatan (JFF31). Versi 1.2 CF selektif dan kesimpulan berperingkat.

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
- **Hasil:** semua kandidat diagnosis CF minimal 35 persen berperingkat dengan persen, label bukti, fakta pendukung dan penentang, saran tiap kandidat, kesimpulan antara, jejak aturan HOW beserta hitungan CF, sumber, dan fakta yang masih kurang. Ubah jawaban atau ulangi untuk mengevaluasi kembali.
- **Basis pengetahuan:** tabel semua fakta, aturan, kesimpulan, metode, dan referensi.
- **Mode input lengkap** pada konsultasi: isi fakta sesuai kasus spontan dosen, atau pilih salah satu dari enam skenario. Klik Jalankan inferensi. Contoh kasus tidak menjalankan diagnosis hardcoded; semuanya melalui API dan engine yang sama.

## Algoritma

Fakta Y/N adalah literal eksplisit; U (unknown) tidak masuk memori kerja. Rule diaktifkan hanya bila seluruh premis cocok. Pilih rule dengan premis terbanyak, lalu ID terkecil. Tambahkan kesimpulan dan catat aturan; ulangi sampai tidak ada aturan aktif yang belum diproses. Setiap rule dipicu sekali. HOW menelusuri semua jalur pendukung diagnosis dan hitungan CF. CF fakta yakin 1,0, ragu 0,7 hanya fakta ambigu, belum tahu 0; CF aturan 0,70 sampai 0,95 dari kekhususan bukti; kontribusi premis terlemah kali CF aturan; gabungan searah CF1 + CF2 x (1 - CF1). Detail di docs/CF_SELEKTIF.md. Tidak ada rule domain yang ditulis sebagai if-else pada engine. Pertanyaan adaptif didefinisikan dalam JSON terpisah, tidak menentukan diagnosis.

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

Enam kasus utama cocok dengan hasil harapan; 21 metode uji unit lulus dan keseluruhan 17 rule tercakup. Ini verifikasi model dan aplikasi API, bukan akurasi diagnosis jaringan dunia nyata. Pengujian visual browser diblokir oleh kebijakan lingkungan pengujian. Lakukan checklist browser dan uji Windows sebelum presentasi (lihat `docs/QA.md`).

## Batasan dan integritas

Why-FI tidak memindai, mengubah pengaturan, atau memperbaiki jaringan secara otomatis. Keluaran merupakan indikasi awal dari jawaban pengguna, bukan bukti kerusakan perangkat atau ISP. Pengujian dilakukan pada skenario sintetis; validasi kasus lapangan dan pemeriksaan sumber oleh kelompok masih diperlukan. Ruang lingkup Wi-Fi Windows yang terlihat, tidak mencakup jaringan tersembunyi, autentikasi enterprise, diagnosis protokol, dan kerusakan fisik. Jawaban harus merujuk pada pemeriksaan yang sama, bukan mencampur kondisi sebelum dan sesudah perbaikan.

AI generatif membantu perancangan basis aturan, implementasi kode, dokumentasi dan pengujian. Sumber domain tercatat di `knowledge/sources.json` dan setiap rule memiliki daftar sumber. Kode dan desain diimplementasikan khusus Why-FI, tanpa menyalin template eksternal; referensi Anti-Slop dan aksesibilitas tercatat di `docs/DESIGN.md`. Python standard library dan browser digunakan tanpa pustaka eksternal. Nama kelompok dan anggota lain belum diketahui.

## Deploy Vercel

Repo ini dapat dideploy sebagai proyek Vercel Python. `vercel.json` mengarahkan halaman dan aset ke `static/`, sedangkan `api/index.py` melayani `/api/knowledge` dan `/api/infer` dengan engine yang sama seperti server lokal.
