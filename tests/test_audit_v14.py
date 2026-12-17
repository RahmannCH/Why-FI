import json
import unittest
from pathlib import Path

from engine import evaluate, load_knowledge

ROOT = Path(__file__).resolve().parents[1]
KB = load_knowledge()
JS = (ROOT / 'static/app.js').read_text(encoding='utf-8')
CSS = (ROOT / 'static/style.css').read_text(encoding='utf-8')


class AuditV14LogicTest(unittest.TestCase):
    def test_joint_deferred_facts_stay_missing(self):
        answers = {
            'F01': 'Y', 'F02': 'Y', 'F05': 'Y', 'F11': 'N',
            'F14': 'U', 'F15': 'U', 'F12': 'U', 'F13': 'Y', 'F08': 'N',
        }
        result = evaluate(answers, 'general', KB)
        self.assertEqual(result['status'], 'partial')
        self.assertIsNone(result['next'])
        self.assertEqual(result['missing'], ['F12', 'F14', 'F15'])
        self.assertIn('F12, F14, F15', result['stop_reason'])
        self.assertEqual(
            result['audit']['forced_if_answered'].get('F14'), 'N'
        )

    def test_joint_deferred_unanswered_implied_not_asked(self):
        # Belum dijawab dan nilainya terpaksa oleh F13: tidak ditanyakan
        # ulang sebagai pertanyaan tersirat. Jalur konsultasi nyata
        # melewati jawaban U, yang ditangani test sebelumnya.
        answers = {
            'F01': 'Y', 'F02': 'Y', 'F05': 'Y', 'F11': 'N',
            'F13': 'Y', 'F08': 'N',
        }
        result = evaluate(answers, 'general', KB)
        self.assertEqual(result['status'], 'partial')
        self.assertEqual(
            result['audit']['forced_if_answered'].get('F14'), 'N'
        )

    def test_transitive_prerequisite_conflicts(self):
        for answers in (
            {'F01': 'N', 'F11': 'N', 'F14': 'Y'},
            {'F02': 'N', 'F11': 'N', 'F01': 'Y'},
            {'F05': 'N', 'F14': 'Y', 'F01': 'Y', 'F02': 'Y'},
            {'F01': 'A', 'F02': 'Y', 'F05': 'N', 'F06': 'Y'},
        ):
            with self.subTest(answers=answers):
                self.assertEqual(
                    evaluate(answers, 'general', KB)['status'], 'invalid'
                )

    def test_signal_exception_not_conflict(self):
        answers = {'F02': 'Y', 'F08': 'N', 'F09': 'Y', 'F05': 'Y', 'F10': 'Y'}
        self.assertNotEqual(evaluate(answers, 'general', KB)['status'], 'invalid')

    def test_not_applicable_relevance_and_stop_reason(self):
        result = evaluate({'F01': 'A'}, 'general', KB)
        self.assertEqual(result['audit']['not_applicable_relevant'], ['F01'])
        self.assertIn('tidak berlaku: F01', result['stop_reason'])
        self.assertIn({'id': 'F01', 'type': 'A'}, result['missing_details'])

    def test_joint_unknown_relevance(self):
        for value in ('U', 'C', 'A'):
            answers = {f'F{i:02d}': value for i in range(1, 16)}
            result = evaluate(answers, 'general', KB)
            self.assertEqual(len(result['missing_details']), 15, value)

    def test_r14_has_edge_source(self):
        rules = {r['id']: r for r in KB['rules']}
        self.assertEqual(rules['R14']['sources'], ['S05', 'S07'])
        self.assertEqual(len(KB['sources']), 7)


class AuditV14ApiTest(unittest.TestCase):
    def test_post_route_and_content_type_guards(self):
        api = (ROOT / 'api/index.py').read_text(encoding='utf-8')
        app = (ROOT / 'app.py').read_text(encoding='utf-8')
        self.assertIn('if path != "/api/infer":', api)
        self.assertIn('application/json', api)
        self.assertIn('application/json', app)
        self.assertIn('do_PUT', api)
        self.assertIn('do_PUT', app)


class AuditV14UiTest(unittest.TestCase):
    def test_diagnosis_before_timeline_and_no_repeated_proof(self):
        self.assertLess(JS.index('r.diagnoses.map'), JS.index('Perjalanan pemeriksaan'))
        self.assertNotIn('Pembuktian Antara', JS)
        self.assertIn('Jejak inferensi ringkas', JS)
        self.assertIn('Ekspor data JSON lengkap', JS)
        self.assertIn('why-fi-data-lengkap.json', JS)

    def test_touch_targets_and_tablet_breakpoint(self):
        self.assertIn('summary{min-height:44px', CSS)
        self.assertIn('@media(max-width:980px){.workspace{grid-template-columns:1fr}', CSS)
        self.assertIn('.result-actions{display:grid', CSS)

    def test_print_conclusion_before_history(self):
        print_js = JS.split('function printReportHTML')[1]
        self.assertLess(
            print_js.index('Kesimpulan berperingkat'),
            print_js.index('Riwayat input pengguna'),
        )


if __name__ == '__main__':
    unittest.main()
