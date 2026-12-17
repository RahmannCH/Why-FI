# Certainty Factor Selektif Why-FI v1.3 (kandidat lokal)

Dokumen ini bahan bab metode dan pengujian laporan. CF adalah keyakinan sistem pakar, bukan peluang statistik dan bukan kepastian kerusakan.

## Prinsip selektif

Opsi ragu hanya diberikan pada fakta observasional subjektif. Fakta tegas cukup Ya, Tidak, atau belum tahu tiga jenis (belum dicek, tidak bisa dicek, tidak berlaku), karena hasilnya dapat diperiksa langsung. Ketidakpastian hanya dimodelkan di tempat ketidakpastian itu nyata, supaya pengguna tidak dipaksa menilai keyakinan pada hal yang jelas dan antarmuka tidak penuh.

| Fakta | Jenis | Alasan |
|---|---|---|
| F01 Kesiapan Wi-Fi | Tegas | Fitur dapat dicoba diaktifkan, hasil terlihat pada pengaturan. |
| F02 Deteksi jaringan | Tegas | Nama jaringan muncul atau tidak pada daftar. |
| F03 Deteksi pembanding | Tegas | Nama jaringan pada perangkat lain muncul atau tidak. |
| F04 Deteksi jaringan lain | Tegas | Daftar jaringan lain muncul atau tidak. |
| F05 Sambungan Wi-Fi | Tegas | Status tersambung terlihat pada indikator. |
| F06 Pesan kata sandi | Tegas | Pesan muncul atau tidak, dapat dibaca. |
| F07 Sambungan pembanding | Tegas | Perangkat lain tersambung atau gagal. |
| F08 Kekuatan sinyal | Ambigu | Indikator garis sinyal perkiraan visual, batas lemah tidak baku. |
| F09 Pengaruh jarak | Ambigu | Membaik adalah perbandingan pengamatan sebelum dan sesudah pindah. |
| F10 Kestabilan | Ambigu | Sering melambat atau terputus adalah penilaian frekuensi dan rasa. |
| F11 Akses situs | Tegas | Dua situs terbuka atau gagal; hasil campuran masuk belum tahu. |
| F12 Akses pembanding | Tegas | Dua situs pada perangkat lain terbuka atau gagal. |
| F13 Jaringan alternatif | Tegas | Dua situs pada jaringan alternatif terbuka atau gagal. |
| F14 Login jaringan | Tegas | Halaman login muncul atau tidak. |
| F15 Browser pembanding | Tegas | Dua situs pada browser lain terbuka atau gagal. |

Nilai jawaban: Y Ya yakin CF fakta 1,0. N Tidak (yakin bahwa tidak) CF fakta 1,0 untuk arah tidaknya. YR Sepertinya ya CF 0,7, hanya F08 F09 F10. NR Sepertinya tidak CF 0,7, hanya F08 F09 F10. U belum dicek, C tidak bisa dicek, A tidak berlaku, ketiganya CF 0 dan tidak pernah dianggap Tidak. YR atau NR pada fakta tegas ditolak sebagai jawaban tidak valid.

## CF aturan

CF aturan diturunkan dari kekhususan bukti, bukan dipilih bebas per aturan. Satu premis adalah bukti tunggal atau rantai temuan antara, CF 0,70. Dua premis pembeda yang saling menguatkan, CF 0,80. Tiga premis khas yang bersama membedakan kandidat, CF 0,90. Empat premis khas termasuk pembanding, CF 0,95.

| Aturan | Premis | Kesimpulan | CF aturan |
|---|---:|---|---:|
| R01 | 1 | K01 | 0,70 |
| R02 | 2 | I01 | 0,80 |
| R03 | 1 | K01 | 0,70 |
| R04 | 3 | K04 | 0,90 |
| R05 | 3 | I02 | 0,90 |
| R06 | 1 | K02 | 0,70 |
| R07 | 2 | K02 | 0,80 |
| R08 | 3 | K04 | 0,90 |
| R09 | 3 | I03 | 0,90 |
| R10 | 3 | I03 | 0,90 |
| R11 | 1 | K03 | 0,70 |
| R12 | 2 | I04 | 0,80 |
| R13 | 2 | K02 | 0,80 |
| R14 | 3 | K04 | 0,90 |
| R15 | 3 | K04 | 0,90 |
| R16 | 4 | K05 | 0,95 |
| R17 | 4 | K04 | 0,95 |

## Rumus

Kontribusi satu aturan yang terpicu adalah CF premis terlemah dikali CF aturan. Premis temuan antara memakai CF temuan antara itu. Beberapa aturan menuju kesimpulan yang sama digabung rumus CF standar searah:

CF gabungan = CF1 + CF2 x (1 - CF1)

Ambang tampil kandidat 35 persen. Semua kandidat yang melewati ambang tampil ditampilkan berperingkat CF tertinggi, lengkap fakta pendukung, premis jalur aturan lain yang tidak terpenuhi, dan saran tiap kandidat. Ambang diagnosis utama 50 persen; di bawah itu hasil disebut temuan sementara, kandidat tetap ditampilkan sebagai opsi. Label bukti kuat mulai 75 persen, sedang mulai 50 persen, lemah di bawah 50 persen. Aturan berhenti mempertimbangkan status, diagnosis utama, CF kandidat teratas, daftar dan urutan kandidat, kelas kekuatan bukti, temuan saat belum ada kandidat, serta saran spesifik. Simulasi menggunakan Y/N, YR/NR pada fakta ambigu dan U sebagai penundaan. C/A yang telah diisi tetap. U tidak ditanyakan ulang secara otomatis. Selisih kecil CF alternatif dalam kelas yang sama tidak memperpanjang konsultasi.

## Contoh hitung manual beberapa kesimpulan

Kasus bercabang: F02 Ya, F05 Ya, F08 Ya tapi ragu, F10 Ya tapi ragu, F11 Tidak, F14 Tidak, F12 Ya.

1. R10 premis F05 CF 1,0, F08 CF 0,7, F10 CF 0,7. Premis terlemah 0,7. Kontribusi I03 = 0,7 x 0,90 = 0,63.
2. R11 premis I03 CF 0,63. Kontribusi K03 = 0,63 x 0,70 = 0,441, tampil 44 persen, bukti lemah.
3. R12 premis F05 CF 1,0, F11 CF 1,0. Kontribusi I04 = 1,0 x 0,80 = 0,80.
4. R15 premis I04 CF 0,80, F14 CF 1,0, F12 CF 1,0. Premis terlemah 0,80. Kontribusi K04 = 0,80 x 0,90 = 0,72, tampil 72 persen, bukti sedang.

Hasil berperingkat: peringkat 1 K04 indikasi gangguan perangkat atau aplikasi CF 72 persen, peringkat 2 K03 indikasi gangguan kualitas sinyal CF 44 persen. Sistem tidak memaksa satu kesimpulan karena bukti memang bercabang.

Contoh gabungan searah kasus kata sandi T02: I02 CF 0,90 dari R05. R06 kontribusi K02 = 0,90 x 0,70 = 0,63. R07 kontribusi = 0,90 x 0,80 = 0,72. Gabungan = 0,63 + 0,72 x (1 - 0,63) = 0,8964, tampil 90 persen, bukti kuat, konsultasi dapat melanjutkan F08 untuk memeriksa alternatif kualitas sinyal; ini perubahan kebijakan stop pada v1.3, bukan perubahan CF K02.

Enam kasus utama: T01 K01 56 persen, T02 K02 90 persen, T03 K03 63 persen, T04 K04 72 persen, T05 K05 76 persen, T06 temuan antara I04 80 persen tanpa diagnosis akhir karena bukti pembanding belum ada.

## Sensitivitas bobot ragu

Kasus bercabang di atas diuji bobot ragu 0,6, 0,7, dan 0,8. CF K03 berubah 38, 44, dan 50 persen, sedangkan peringkat utama tetap K04 72 persen pada ketiganya. Jadi bobot ragu memengaruhi besar keyakinan kandidat sinyal, tetapi tidak membalik peringkat utama pada kasus uji ini. Batasnya jujur: sensitivitas ini bukti pada kasus uji, bukan jaminan semua kasus lapangan.

## Kalimat jawab dosen

Kenapa hanya beberapa pertanyaan ada ragu? Karena ketidakpastian hanya dimodelkan pada fakta observasional subjektif F08, F09, F10. Fakta status sistem dan hasil uji langsung bersifat tegas, hasil campuran ditampung belum tahu tiga jenis.

CF persen itu dari mana? CF fakta yakin 1,0, ragu 0,7, belum tahu 0. CF aturan dari kekhususan bukti, satu premis 0,70, dua premis 0,80, tiga premis 0,90, empat premis 0,95. Kontribusi premis terlemah kali CF aturan, gabungan searah CF1 + CF2 x (1 - CF1). HOW menampilkan hitungan tiap aturan.

Apakah 72 persen berarti peluang rusak 72 persen? Bukan. Itu keyakinan sistem pakar berdasarkan aturan dan jawaban pengguna, bukan peluang statistik. Karena itu label kuat sedang lemah dan bukti pendukung dan premis jalur lain yang tidak terpenuhi selalu ditampilkan bersama persen.

Kenapa kesimpulan bisa lebih dari satu? Karena bukti dapat bercabang. Semua kandidat CF minimal 35 persen ditampilkan berperingkat dengan saran masing masing. Diagnosis utama minimal 50 persen, di bawah itu temuan sementara.

## Batasan metodologis

Bobot aturan berdasarkan jumlah premis adalah heuristik desain, bukan nilai empiris atau bobot yang disediakan sumber resmi. R06 dan R07 berbagi I02; R09 dan R10 berbagi F08. Penggabungan searah dapat memperkuat bukti yang berkorelasi. Rumus dipertahankan agar baseline tidak berubah; fakta yang tidak memenuhi jalur lain tidak mengurangi CF secara numerik. Jika dua kandidat memiliki CF sama, urutan hanya pemecah seri. Ambang diterapkan pada CF sebelum pembulatan.
