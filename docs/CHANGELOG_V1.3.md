# Audit dan perubahan kandidat Why-FI v1.3

## Baseline terverifikasi

ZIP pengguna diekstrak ke salinan baru; ZIP dan folder v1.2 tidak diubah. Commit referensi `a931729145bd273f0d67d3f7eb7f3247a2ce1b19`. Hash blob Git dari `engine.py`, `tests/test_engine.py`, `static/app.js`, serta keenam JSON `knowledge/` cocok dengan hasil fetch GitHub pada commit tersebut (9 file diperiksa byte-per-byte). Tidak mengklaim semua file ZIP identik dengan seluruh tree repo. Uji ulang v1.2: 21 lulus.

## Kontrak dipertahankan

15 fakta, 17 aturan, 4 kesimpulan antara, 5 diagnosis, 6 sumber. `rules.json`, `conclusions.json`, `sources.json`, `flows.json` dan `tests/cases.json` tidak diubah. CF fakta 1/0,7/0; CF aturan 0,70/0,80/0,90/0,95; min premis dan gabungan searah; ambang 35/50/75%. Tidak ada framework baru atau dependency runtime. Tidak ada identitas/NIM/teks pengungkapan AI pada situs publik. Atribusi akademik tetap pada dokumentasi/lampiran laporan.

## Perubahan aktual

| Area | v1.2 | v1.3 |
|---|---|---|
| Kandidat <50% | `primary` walau partial | `primary=null`, `top_candidate` dan `leading_candidate` |
| Simulasi | Y/N, U dibaca dari fixed | Y/N/YR/NR sesuai jenis fakta, U sebagai penundaan; assignment simulasi U menjadi jawaban yang benar |
| Kriteria relevansi | fokus kandidat utama | daftar/urutan kandidat, kelas bukti, saran, temuan, status dan CF teratas; selisih kecil CF alternatif tidak memaksa pertanyaan |
| Constraint | 43 | 39; empat larangan F08=N bersama F09/F10=Y/N dihapus karena sinyal tidak lemah tidak bertentangan dengan hasil pengamatan jarak/kestabilan; R09/R10 tetap mensyaratkan sinyal lemah |
| Gating F08 | F01=Y/U | F01=Y/U/C dengan F02=Y; tetap bukan fakta otomatis |
| HOW | kontribusi bulat | nilai presisi, jawaban/premis, langkah gabungan termasuk temuan antara |
| Bukti lawan | label fakta penentang | premis jalur lain yang tidak terpenuhi; tidak mengurangi CF |
| Hasil seri | urutan deterministik | penjelasan CF setara dan pemecah seri |
| Jawaban | mutasi sebelum API sukses | snapshot atomik dan draft terpisah, retry tanpa mismatch |
| API | analisis dua kali; rute longgar | evaluate satu analisis, rute jelas, 404, CSP header selaras; bar CF memakai progress native |
| Validasi skema | cek rule | tambahan siklus navigasi, constraint duplikat, cache terkait hash/parameter |
| UI | WHY panjang di permukaan, N Tidak yakin | WHY detail melalui disclosure, label Ya/Tidak/Sepertinya ya/Sepertinya tidak, busy state, data hasil tepat; layout asli dipertahankan |
| Dokumen | R09/R10 dan angka test lama | sinkronisasi tabel dan diagram, bukti aktual, batasan |

## Perubahan ekspektasi test lama

- T02 tetap K02 0,8964. Setelah kata sandi salah, F07 tidak diperlukan, tetapi F08 dapat ditanyakan agar kandidat tambahan relevan tidak terlewat. Tes yang sebelumnya mengharapkan stop langsung diperbarui sesuai kebijakan baru.
- Kandidat K03 0,441 memiliki status partial, bukan primary. Tes mengakses `top_candidate`.
- F08=N dan F09/F10=Y bukan kontradiksi. Tes penolakan diubah menjadi tes penerimaan tanpa K03.
- Kalimat stop tidak lagi mengklaim semua detail hasil tidak berubah.
- Enumerasi biner menggunakan inti engine yang sama dengan prepared KB untuk menghindari biaya hash berulang. Semua kombinasi tetap diperiksa. Test tambahan memakai evaluator terpisah dan ruang cabang sah.

## Batasan dan gate

CF merupakan heuristik, tidak terkalibrasi; kontribusi dapat berbagi bukti asal. Tidak menambah rule untuk kasus sinyal kuat tetapi tidak stabil atau keberhasilan hotspot alternatif; keluaran mungkin belum spesifik. Beberapa constraint lain masih mendefinisikan ruang lingkup konsultasi, bukan hukum fisik jaringan. Pemilihan pertanyaan adalah heuristik dampak atas simulasi yang terdefinisi, bukan jaminan urutan optimal global atau seluruh kondisi lapangan. C/A tetap sesuai input; U tidak ditanyakan ulang otomatis. R14 perlu penguatan sumber dan semua rule memerlukan validasi kelompok. Redesign visual menyeluruh, laporan, PPT, uji perangkat nyata, push dan deployment belum dilakukan. Kandidat ini belum merupakan release produksi.
