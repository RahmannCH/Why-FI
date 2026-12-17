# Why-FI v1.3.1

Perbaikan berdasarkan screenshot hasil di HP pada 18 Desember 2026.

- HOW, Pembuktian temuan antara, Jejak inferensi lengkap, Paket audit inferensi, dan Fakta pemeriksaan terbuka secara default di halaman hasil. Pengguna tetap dapat menutupnya satu per satu atau memakai tombol Buka semua rincian dan Tutup semua rincian.
- WHY, bantuan cara memeriksa, aturan terkait, dan pilihan belum tahu pada layar pertanyaan tetap tertutup agar konsultasi tidak terasa penuh.
- Kode fakta, aturan, kesimpulan antara, kesimpulan akhir, dan sumber memakai label monospace tebal dengan latar tipis. Kode antara tampil sebagai I01 dengan huruf I kapital yang dibedakan dari huruf l kecil.
- Halaman hasil menampilkan timeline Perjalanan pemeriksaan dari keluhan awal, tiap pertanyaan dan jawaban, kembali atau perubahan jawaban, pemuatan contoh kasus, sampai inferensi input lengkap.
- Tombol Cetak / simpan PDF lengkap menghasilkan laporan cetak A4 berisi ringkasan, riwayat input step by step, fakta final seluruh 15 fakta, konflik bila ada, temuan antara, jejak aturan menurut urutan terpicu, hitungan CF, kesimpulan berperingkat, pendukung, jalur tidak didukung, saran, bukti yang masih diperlukan, paket audit, metode CF, sumber, hash basis pengetahuan, serta nomor halaman.
- Ekspor JSON kini ikut memuat waktu mulai, keluhan, dan jurnal perjalanan.
- Logic aturan, CF selektif F08 F09 F10, ambang tampil 35 persen, ambang diagnosis 50 persen, dan basis pengetahuan tidak berubah.
