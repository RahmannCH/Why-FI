# QA Why-FI v1.3 (kandidat lokal)

## Bukti eksekusi

- Baseline ZIP v1.2: 21/21 metode unittest lulus ulang, log `baseline-v12-test-results.txt`.
- v1.3: 33/33 metode unittest lulus, log `test-results.txt`. 21 metode lama dipertahankan dengan perubahan ekspektasi yang dijelaskan di changelog, ditambah 12 metode. Pengujian biner dijalankan pada inti engine yang sama menggunakan basis pengetahuan yang sudah disiapkan, bukan membangun ulang hash untuk setiap vektor.
- 32.143 vektor cabang yang sah (Y/N, ragu pada fakta ambigu, U/C jika layak, A jika tidak layak) diperiksa dengan `_core` aktual dan evaluator rekursif independen berbasis Decimal. Diagnosed 9.299, partial 21.906, undetermined 938, invalid 0. Seluruh 17 aturan terjangkau. Ini bukan enumerasi seluruh interaksi/semua kombinasi bebas.
- 343 kombinasi F08/F09/F10 dalam konteks F01/F02/F05=Y: 18 diagnosed, 30 partial, 295 undetermined. Tidak ada perbedaan dengan evaluator independen.
- 32.768 kombinasi Y/N tanpa A seluruhnya invalid. Ini uji penolakan constraint, bukan cakupan kasus sah.
- 6 kasus utama dipertahankan; `case-results.json` memuat respons aktual API dan hash KB. T06 tidak menghasilkan diagnosis akhir meski pemeriksaan tambahan bisa tersedia.
- 24 pemeriksaan HTTP: handler lokal dan handler Vercel diuji secara lokal, bukan deployment baru. Keenam respons sama; aset, rute, input tidak sah, dan konflik diuji.
- 19 pemeriksaan Chromium: sumber HTML/CSS/JS asli dimuat pada harness dan fetch diarahkan ke API HTTP lokal aktual. Termasuk kegagalan API yang sengaja disimulasikan, retry, kandidat lemah, hasil bercabang, WHY/HOW, dan overflow halaman hasil pada lima viewport. Bukti di `browser-test-results.txt`. Navigasi localhost Chromium diblokir administrator. CSP aktual, deployment, HP fisik, dan Windows belum diuji.
- Screenshot `preview-*-v13.png` adalah render program aktual di harness, bukan mockup atau screenshot produksi. Jangan gunakan sebagai bukti HP nyata.

## Pemeriksaan sebelum rilis

- [ ] Uji salinan bersih di Windows: `py -3 app.py` atau `run.bat`.
- [ ] Buka localhost di Chrome/Edge secara langsung dan cek console/CSP.
- [ ] Uji HP fisik dan keyboard, fokus, aria-live, serta offline.
- [ ] Konfirmasi domain Wi-Fi tidak bentrok, nomor kelompok dan anggota.
- [ ] Verifikasi setiap rule bersama kelompok dan perkuat sumber R14.
- [ ] Setujui PRD visual sebelum redesign menyeluruh.
- [ ] Jalankan semua test setelah perubahan; ambil screenshot aktual versi final untuk laporan.
- [ ] Persetujuan push dan deployment secara terpisah.

## Demo singkat

T04 memperlihatkan K04 72%, R12 → I04 → R15 → K04. T02 menunjukkan 89,64% yang dibulatkan 90% dan langkah penggabungan. Kasus bercabang menunjukkan K04 72% dan K03 44%; F09=Y menaikkan K03 menjadi 60,42% tanpa mengganti K04. T06 menunjukkan I04 80% tanpa diagnosis akhir. Gunakan mode lengkap untuk kasus spontan dosen. Jelaskan bahwa CF heuristik, bukan akurasi statistik.
