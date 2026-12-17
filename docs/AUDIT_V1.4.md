# Audit mendalam Why-FI v1.4 dan checklist brief JFF31

Tanggal audit 18 Desember 2026. Basis v1.3.2 commit 42bc4d7.

## Temuan dan eksekusi

| Area | Temuan | Status |
|---|---|---|
| Logic | Fakta belum dicek bersama F12 F14 F15 hilang dari missing | Diperbaiki, regression test |
| Logic | Constraint belum transitif, fakta hilir mengabaikan prasyarat hulu | Diperbaiki, regression test |
| Logic | Tidak berlaku relevan tidak disebut alasan berhenti | Diperbaiki |
| Logic | Relevansi belum tahu dihitung satu per satu | Diperbaiki bersama |
| API | POST Vercel menerima rute salah dan Content-Type apa pun | Diperbaiki 404 dan 415 |
| Referensi | R14 uji browser lain tanpa sumber eksplisit | S07 Edge ditambahkan |
| Referensi | Narasi vendor tidak sesuai sumber aktif | Diluruskan 6 Microsoft 1 Google |
| UI | Diagnosis terkubur di bawah timeline, aturan diulang 3 sampai 4 kali | Ditata ulang, bukti satu kali |
| PDF | 8 halaman, kesimpulan halaman 5, halaman yatim | Disusun ulang kesimpulan awal |
| UI | Tablet 768 dua kolom sempit, target sentuh di bawah 44px | Breakpoint 980, target 44px |
| UX | Fokus melompat, loading jauh, submit kosong, error tanpa coba lagi | Diperbaiki |

## Checklist brief

| Ketentuan | Bukti | Status |
|---|---|---|
| Kelompok maks 3, domain berbeda | Identitas dan konfirmasi domain belum final | Menunggu manusia |
| Program sistem pakar IF THEN | 17 aturan JSON, forward chaining engine | Lulus |
| Minimum 15 aturan | 17 aturan R01 sampai R17 | Lulus |
| Minimum 4 kesimpulan akhir | 5 kesimpulan K01 sampai K05 | Lulus |
| Minimum 2 kesimpulan antara | 4 kesimpulan I01 sampai I04 | Lulus |
| Basis pengetahuan terpisah | knowledge JSON terpisah dari engine.py | Lulus |
| HOW wajib | HOW proof premis hitungan CF tiap diagnosis | Lulus |
| WHY dan resolusi konflik | WHY dinamis, specificity dan peringkat CF | Lulus |
| CF nilai tambah | CF selektif F08 F09 F10, ambang 35 50 75 | Lulus |
| Minimum 5 kasus uji | 6 kasus T01 sampai T06 plus 50 unittest | Lulus |
| Sumber tiap aturan | Matriks R01 sampai R17 di docs/KNOWLEDGE.md | Lulus, validasi kelompok tersisa |
| Pengungkapan AI | README dan lampiran laporan | Lulus untuk laporan |
| Laporan PDF maks 30 halaman | Dibuat terpisah versi Jono dan prompt GPT | Menunggu finalisasi identitas |
| Presentasi demo maks 10 menit | Slide dan naskah dibuat terpisah | Menunggu latihan |
| Tenggat 22 Desember 2026 23.00 | Pengumpulan LMS belum dilakukan | Menunggu manusia |

## Batas yang tetap jujur

CF heuristik bukan peluang, bukti antaraturan dapat berbagi premis,
ambang tampil 35 persen praktis tidak menyaring kandidat pada basis ini,
K01 dan K03 tidak mencapai label kuat, sinyal kuat tetapi tidak stabil
dan F13 tanpa aturan sendiri adalah batas cakupan. Uji HP fisik, Windows,
validasi pakar atau kelompok, identitas, dan domain belum terbukti.
