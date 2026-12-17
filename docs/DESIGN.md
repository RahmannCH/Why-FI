# Design notes: Minimalist Network Utility

- Fokus satu tugas per layar, istilah sehari-hari, bantuan pemeriksaan dengan disclosure, bukan dashboard statistik generik.
- Palet kertas hangat, tinta gelap, aksen hijau; tidak ada gradient, glassmorphism, animasi dekoratif, ikon berlebih, atau klaim skor kesehatan jaringan palsu.
- Hierarki judul dan tombol konsisten, responsive CSS, native button/select/details, focus ring, label input, dan pesan kesalahan yang eksplisit.
- Tidak ada font atau aset CDN; logo dan ilustrasi SVG dibuat untuk project.
- Referensi: Ferousco-dev Anti-Slop Design (https://github.com/ferousco-dev/anti-slop-design) dan miqdadbadjuber Anti-Slop (https://github.com/miqdadbadjuber/anti-slop), digunakan sebagai rujukan prinsip, tidak diinstal sebagai skill runtime dan tidak menyalin kode. Halaman skill pertama tidak dapat dibuka penuh pada sesi ini.
- W3C WAI Forms Tutorial: https://www.w3.org/WAI/tutorials/forms/ (label, instruksi, dan validasi).
- Audit kode dan CSS dilakukan. Versi 1.3 mempertahankan palet dan layout utama, memperbaiki label, disclosure WHY, state pemrosesan, ketepatan HOW dan progress CF. Harness Chromium memuat sumber asli dan menjembatani fetch ke server lokal aktual; halaman hasil diperiksa pada 320, 390, 768, 1024 dan 1440 px. Navigasi lokal langsung diblokir; bukan bukti HP fisik atau produksi. Redesign menyeluruh belum dilaksanakan karena gate PRD dan persetujuan visual. Tidak ada klaim lulus WCAG formal.
