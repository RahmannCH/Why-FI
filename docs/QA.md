# QA dan persiapan demo

## Terverifikasi dalam lingkungan pembangunan
- 10 metode unittest lulus; 6/6 skenario utama sesuai ekspektasi, 17/17 rule terpicu dalam suite utama + tambahan.
- API HTTP: 4 aset statis dilayani (HTML/JS/CSS/SVG); enam skenario diuji melalui POST /api/infer; alur pertanyaan adaptif dan diagnosis alternatif saat F12 unknown berhasil; input ID tidak sah ditolak 400; konflik masukan ditampilkan sebagai invalid; akses file di luar daftar aset ditolak 404.
- `node --check static/app.js` berhasil.
- Browser Chromium tidak dapat membuka localhost (ERR_BLOCKED_BY_ADMINISTRATOR). Karena itu screenshot, tampilan responsif aktual, interaksi browser dan kesiapan Windows belum dinyatakan lolos.

## Checklist sebelum UAS (jalankan di laptop sendiri)
- [ ] Ekstrak ZIP, jalankan run.bat, pastikan beranda muncul.
- [ ] Uji desktop dan ukuran jendela sempit; pastikan tidak ada overflow kecuali tabel pengetahuan yang dapat digulir.
- [ ] Pilih keluhan internet; masukkan jawaban, buka HOW dan WHY.
- [ ] Uji “Saya tidak bisa memastikan” pada F12; periksa pertanyaan jaringan alternatif dan hasil sementara.
- [ ] Gunakan Kembali dan ubah jawaban; periksa hasil lama tidak terbawa.
- [ ] Mode lengkap: jalankan keenam kasus, serta kasus spontan tanpa preset.
- [ ] Uji keyboard (Tab, Enter, Space), fokus terlihat, dan pesan konflik.
- [ ] Uji offline; source link memang memerlukan internet, tetapi engine dan UI tidak.
- [ ] Ambil screenshot beranda, konsultasi, diagnosis/HOW, basis pengetahuan untuk laporan; jangan mengarang screenshot.
- [ ] Verifikasi setiap rule dan sumber secara manual; validasi kasus nyata bila memungkinkan.

## Demo ringkas
1. Buka basis pengetahuan dan tunjukkan JSON rule R12, R15 serta engine.py.
2. Jalankan T04: F05=Y, F11=N, F12=Y, F14=N; hasil K04. Buka HOW untuk melihat R12 → I04 → R15 → K04.
3. Jalankan T06: bukti pembanding tidak tersedia; temuan I04, tanpa diagnosis palsu.
4. Terima kasus baru dosen dengan mode input lengkap. Gunakan fakta sesuai kasus; yang tidak disebutkan tetap belum diperiksa.
5. Jelaskan specificity, pemisahan knowledge base, unknown, dan batasan sistem.

## CF selektif v1.2

Opsi ragu hanya F08, F09, F10. Kandidat CF minimal 35 persen ditampilkan berperingkat, diagnosis utama minimal 50 persen, label kuat mulai 75 persen. Detail tabel, rumus, contoh hitung, dan sensitivitas di docs/CF_SELEKTIF.md.
