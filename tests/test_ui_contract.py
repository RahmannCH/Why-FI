import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
JS=(ROOT/'static/app.js').read_text(encoding='utf-8')
CSS=(ROOT/'static/style.css').read_text(encoding='utf-8')
class UiContractTest(unittest.TestCase):
 def test_result_details_open_by_default(self):
  self.assertEqual(JS.count('<details class="detail-open" open>'),4)
  for label in ['Bagaimana sistem menyimpulkan ini? (HOW)','Kesimpulan antara','Jejak inferensi ringkas','Rincian audit inferensi','Fakta pemeriksaan']:
   self.assertIn(label,JS)
 def test_consult_details_remain_closed(self):
  self.assertIn('<details><summary>Kenapa pertanyaan ini diajukan? (WHY)</summary>',JS)
  self.assertIn('<details class="unknown-choices">',JS)
 def test_code_label_distinguishes_capital_i(self):
  self.assertIn('const code=id=>',JS)
  self.assertIn('${code(f.id)}',JS)
  self.assertIn('Cascadia Mono',CSS)
  self.assertIn('letter-spacing:.045em',CSS)
 def test_journal_and_print_report_complete(self):
  for text in ['journal:[]','Riwayat input pengguna dari awal sampai akhir','Fakta final yang dipakai mesin inferensi','Jejak inferensi ringkas menurut urutan aturan terpicu','Kesimpulan berperingkat dan pembuktiannya','Hash basis pengetahuan','Cetak / simpan PDF lengkap','Perjalanan pemeriksaan']:
   self.assertIn(text,JS)
  self.assertIn('@page{size:A4',CSS)
  self.assertIn('counter(page)',CSS)
  self.assertIn('.print-report{display:block}',CSS)
 def test_single_print_button_on_normal_result(self):
  self.assertEqual(JS.count("btn('Cetak / simpan PDF lengkap','print'"),2)
  journey=JS.split('Perjalanan pemeriksaan')[1].split('Jejak inferensi ringkas')[0]
  self.assertNotIn("'print'",journey)
  actions=JS.split('result-actions')[1][:500]
  self.assertIn("btn('Cetak / simpan PDF lengkap','print','primary')",actions)
  self.assertIn("btn('Ekspor data JSON lengkap','export')",actions)
  # Diagnosis tampil sebelum timeline perjalanan.
  self.assertLess(JS.index('r.diagnoses.map'),JS.index('Perjalanan pemeriksaan'))
 def test_no_em_dash_in_changed_ui(self):
  self.assertNotIn('\u2014',JS)
  self.assertNotIn('\u2014',CSS)
if __name__=='__main__':unittest.main()
