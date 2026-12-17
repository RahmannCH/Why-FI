# Why-FI v1.4

Audit mendalam logic, UI/UX, layout, spacing, dan referensi di atas v1.3.2.

## Logic

- Perbandingan penundaan U pada dampak kandidat: fakta belum dicek yang
  hanya menentukan secara bersama, misalnya F12, F14, F15 sesudah F13=Ya,
  tetap masuk daftar bukti yang masih diperlukan dan alasan berhenti.
- `forced_if_answered` di audit menggantikan makna lama `implied_facts`
  (kunci lama dipertahankan sebagai alias).
- Validasi prasyarat keras transitif mengikuti klausa when ke hulu,
  termasuk prasyarat bernilai tidak berlaku. Pengecualian F08 tidak lemah
  bersama F09 atau F10 tetap bukan kontradiksi.
- Relevansi bersama untuk belum dicek, tidak bisa dicek, dan tidak
  berlaku. Alasan berhenti menyebut fakta tidak berlaku yang relevan.
- Fakta belum dijawab yang nilainya terpaksa tidak ditanyakan ulang.

## API dan keamanan

- Handler Vercel menolak POST selain rute inferensi, sama dengan lokal.
- Content-Type application/json diwajibkan, metode selain GET dan POST
  ditolak 405 dengan header keamanan, Referrer-Policy no-referrer.

## Referensi

- S07 Microsoft Edge ditambahkan untuk R14, uji browser pembanding kini
  bersumber eksplisit. R07 ditambah S06, R10 ditambah S01.
- Sumber aktif 7: 6 Microsoft Support dan 1 Google Chrome Help, diakses
  18 Desember 2026. Apple, ASUS, TP-Link, NETGEAR bukan sumber aktif.
- Landasan akademik dilengkapi Giarratano dan Riley serta Buchanan dan
  Shortliffe. Bobot CF tetap heuristik kelompok.

## UI/UX

- Diagnosis tampil sebelum timeline, pembuktian aturan penuh satu kali
  pada HOW, kesimpulan antara ringkas, jejak inferensi ringkas.
- PDF: kesimpulan di awal, riwayat, fakta, kesimpulan antara tabel,
  jejak ringkas, audit, metode, sumber. Tanpa pengulangan pembuktian.
- Target sentuh summary, navigasi, select, tautan sumber minimal 44px.
- Breakpoint workspace 980px, aksi hasil grid dua kolom, ekspor data
  JSON lengkap, copy kesimpulan antara dan rincian audit.
- Fokus tab dan form dipertahankan, ringkasan input lengkap sejak awal,
  peringatan submit kosong, tombol coba lagi bila basis gagal dimuat,
  status loading dekat tombol, umpan balik ekspor dan rincian.

## Test

50 unittest lulus, termasuk 11 test audit v1.4 baru. Ruang cabang sah
32.143 vektor dan 343 kombinasi ambigu tetap cocok evaluator independen.
