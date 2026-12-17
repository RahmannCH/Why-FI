# Design notes: Minimalist Network Utility

- Fokus satu tugas per layar, istilah sehari-hari, bantuan pemeriksaan dengan disclosure, bukan dashboard statistik generik.
- Palet kertas hangat, tinta gelap, aksen hijau; tidak ada gradient, glassmorphism, animasi dekoratif, ikon berlebih, atau klaim skor kesehatan jaringan palsu.
- Hierarki judul dan tombol konsisten, responsive CSS, native button/select/details, focus ring, label input, dan pesan kesalahan yang eksplisit.
- Tidak ada font atau aset CDN; logo dan ilustrasi SVG dibuat untuk project.
- Referensi: Ferousco-dev Anti-Slop Design (https://github.com/ferousco-dev/anti-slop-design) dan miqdadbadjuber Anti-Slop (https://github.com/miqdadbadjuber/anti-slop), digunakan sebagai rujukan prinsip, tidak diinstal sebagai skill runtime dan tidak menyalin kode. Halaman skill pertama tidak dapat dibuka penuh pada sesi ini.
- W3C WAI Forms Tutorial: https://www.w3.org/WAI/tutorials/forms/ (label, instruksi, dan validasi).
- Audit manual code dan CSS telah dilakukan; pengujian visual lintas viewport belum dapat diverifikasi akibat kebijakan Chromium. Tidak ada klaim lulus WCAG formal.
