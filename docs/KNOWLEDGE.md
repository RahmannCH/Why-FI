# Matriks basis pengetahuan Why-FI

Formalisasi aturan dari panduan teknis resmi, bukan kutipan langsung. Validasi kelompok masih diperlukan.

| Rule | IF | THEN | Sumber | Rasionalisasi |
|---|---|---|---|---|
| R01 | F01=N | K01 | S01 | Wi-Fi yang tidak bisa diaktifkan mengarahkan pemeriksaan pada kesiapan perangkat. |
| R02 | F01=Y AND F02=N | I01 | S01, S02 | Wi-Fi dapat diaktifkan, tetapi jaringan tujuan tidak terlihat. |
| R03 | I01=Y | K01 | S01 | Jaringan yang tidak terlihat perlu diperiksa ketersediaan dan jangkauannya. |
| R04 | I01=Y AND F03=Y AND F04=N | K04 | S01, S06 | Perangkat pembanding melihat jaringan, sedangkan laptop tidak melihat jaringan lain. Pemeriksaan laptop relevan. |
| R05 | F01=Y AND F02=Y AND F05=N | I02 | S01, S02 | Jaringan terlihat tetapi sambungan gagal. |
| R06 | I02=Y | K02 | S01 | Sambungan gagal merupakan alasan untuk memeriksa proses penyambungan. |
| R07 | I02=Y AND F06=Y | K02 | S01, S02, S06 | Pesan kata sandi salah memberi bukti tambahan tentang kendala autentikasi. |
| R08 | I02=Y AND F07=Y AND F06=N | K04 | S01, S06 | Perangkat lain dapat menyambung, sementara laptop gagal tanpa pesan kata sandi salah. Pemeriksaan laptop masuk akal. |
| R09 | F02=Y AND F08=Y AND F09=Y | I03 | S03 | Sinyal rendah disertai perbaikan saat mendekati router mendukung dugaan gangguan jangkauan. |
| R10 | F05=Y AND F08=Y AND F10=Y | I03 | S01, S03, S04 | Sinyal rendah bersamaan dengan gangguan berulang mendukung pemeriksaan kualitas sinyal. |
| R11 | I03=Y | K03 | S03 | Temuan kualitas sinyal mengarah pada pemeriksaan jarak dan penghalang. |
| R12 | F05=Y AND F11=N | I04 | S01, S05 | Sambungan Wi-Fi berhasil tetapi kedua situs gagal dibuka. |
| R13 | I04=Y AND F14=Y | K02 | S05 | Halaman login belum diselesaikan dapat membatasi akses internet. |
| R14 | I04=Y AND F14=N AND F15=Y | K04 | S05, S07 | Situs berfungsi di browser lain sehingga pemeriksaan browser awal lebih relevan. |
| R15 | I04=Y AND F14=N AND F12=Y | K04 | S01, S06 | Perangkat lain dapat membuka situs pada jaringan yang sama, sehingga pemeriksaan laptop atau aplikasi relevan. |
| R16 | I04=Y AND F14=N AND F12=N AND F15=N | K05 | S01, S05, S06 | Kegagalan pada perangkat pembanding serta browser alternatif mendukung dugaan gangguan akses bersama. |
| R17 | I04=Y AND F14=N AND F13=N AND F15=N | K04 | S01, S05, S06 | Laptop juga gagal pada jaringan alternatif yang berfungsi dan browser lain, sehingga gangguan pada laptop patut diperiksa. |

## Referensi teknis

- S01: [Fix Wi-Fi connection issues in Windows](https://support.microsoft.com/en-us/windows/experience/connectivity-networking/fix-wi-fi-connection-issues-in-windows). Pemeriksaan Wi-Fi, jaringan yang tidak terlihat, koneksi gagal, perangkat pembanding, aplikasi tertentu.
- S02: [Connect to a Wi-Fi network in Windows](https://support.microsoft.com/id-id/windows/experience/connectivity-networking/connect-to-a-wi-fi-network-in-windows). Pemilihan jaringan dan kredensial.
- S03: [Wi-Fi and your home layout](https://support.microsoft.com/en-us/windows/experience/connectivity-networking/wi-fi-and-your-home-layout). Bagian Check your signal strength: jarak, penghalang, kestabilan.
- S04: [Why is my Internet connection so slow?](https://support.microsoft.com/en-us/windows/experience/connectivity-networking/why-is-my-internet-connection-so-slow). Kualitas koneksi nirkabel dan faktor perlambatan.
- S05: [Fix connection and loading errors in Chrome](https://support.google.com/chrome/answer/6098869). Step 1–4: beberapa situs, koneksi, portal login, pemeriksaan browser.
- S06: [Get connected when setting up your Windows device](https://support.microsoft.com/en-us/windows/experience/connectivity-networking/get-connected-when-setting-up-your-windows-device). Jaringan alternatif, perangkat pembanding, hotspot.
- S07: [What to do if Microsoft Edge isn't working](https://support.microsoft.com/en-us/edge/what-to-do-if-microsoft-edge-isn-t-working). Membuka halaman di browser lain sebagai pembanding, ekstensi, cache, memulai ulang browser. Ditambahkan v1.4 untuk R14.

Sumber aktif v1.4 adalah 6 halaman Microsoft Support (S01, S02, S03, S04, S06, S07) dan 1 halaman Google Chrome Help (S05), diakses 18 Desember 2026. Apple, ASUS, TP-Link, dan NETGEAR adalah riset cadangan awal dan bukan sumber aktif aturan, jadi tidak diklaim di laporan. Aturan IF THEN adalah formalisasi kelompok dari panduan tersebut, bukan kutipan vendor. S02 adalah dukungan prosedur memilih jaringan dan memasukkan kata sandi, bukan panduan diagnosis kegagalan.

## Diagram inferensi (Mermaid)

```mermaid
flowchart LR
  R01{R01}
  F01[F01] -->|N| R01
  R01 --> K01[K01]
  R02{R02}
  F01[F01] -->|Y| R02
  F02[F02] -->|N| R02
  R02 --> I01[I01]
  R03{R03}
  I01[I01] -->|Y| R03
  R03 --> K01[K01]
  R04{R04}
  I01[I01] -->|Y| R04
  F03[F03] -->|Y| R04
  F04[F04] -->|N| R04
  R04 --> K04[K04]
  R05{R05}
  F01[F01] -->|Y| R05
  F02[F02] -->|Y| R05
  F05[F05] -->|N| R05
  R05 --> I02[I02]
  R06{R06}
  I02[I02] -->|Y| R06
  R06 --> K02[K02]
  R07{R07}
  I02[I02] -->|Y| R07
  F06[F06] -->|Y| R07
  R07 --> K02[K02]
  R08{R08}
  I02[I02] -->|Y| R08
  F07[F07] -->|Y| R08
  F06[F06] -->|N| R08
  R08 --> K04[K04]
  R09{R09}
  F02[F02] -->|Y| R09
  F08[F08] -->|Y| R09
  F09[F09] -->|Y| R09
  R09 --> I03[I03]
  R10{R10}
  F05[F05] -->|Y| R10
  F08[F08] -->|Y| R10
  F10[F10] -->|Y| R10
  R10 --> I03[I03]
  R11{R11}
  I03[I03] -->|Y| R11
  R11 --> K03[K03]
  R12{R12}
  F05[F05] -->|Y| R12
  F11[F11] -->|N| R12
  R12 --> I04[I04]
  R13{R13}
  I04[I04] -->|Y| R13
  F14[F14] -->|Y| R13
  R13 --> K02[K02]
  R14{R14}
  I04[I04] -->|Y| R14
  F14[F14] -->|N| R14
  F15[F15] -->|Y| R14
  R14 --> K04[K04]
  R15{R15}
  I04[I04] -->|Y| R15
  F14[F14] -->|N| R15
  F12[F12] -->|Y| R15
  R15 --> K04[K04]
  R16{R16}
  I04[I04] -->|Y| R16
  F14[F14] -->|N| R16
  F12[F12] -->|N| R16
  F15[F15] -->|N| R16
  R16 --> K05[K05]
  R17{R17}
  I04[I04] -->|Y| R17
  F14[F14] -->|N| R17
  F13[F13] -->|N| R17
  F15[F15] -->|N| R17
  R17 --> K04[K04]
```

Kode sumber pengetahuan juga terdapat di JSON.

## CF selektif v1.2

Opsi ragu hanya F08, F09, F10. Kandidat CF minimal 35 persen ditampilkan berperingkat, diagnosis utama minimal 50 persen, label kuat mulai 75 persen. Detail tabel, rumus, contoh hitung, dan sensitivitas di docs/CF_SELEKTIF.md.

## Catatan verifikasi

17 aturan, tujuh sumber, empat kesimpulan antara, dan lima kesimpulan akhir. R14 kini didukung eksplisit S07 untuk uji browser pembanding; validasi kelompok tetap diperlukan. I03 adalah temuan antara, sedangkan K03 adalah kesimpulan akhir meski nama keduanya sama. Tidak ada klaim bobot CF berasal dari Microsoft atau Google.
