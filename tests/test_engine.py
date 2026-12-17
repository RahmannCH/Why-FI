import copy
import itertools
import json
import random
import unittest
from pathlib import Path

from engine import (
    infer,
    load_knowledge,
    next_question,
    next_question_info,
    validate_knowledge,
)

KB = load_knowledge()
CASES = json.loads((Path(__file__).parent / 'cases.json').read_text(encoding='utf-8'))

# Kasus tambahan juga dipakai untuk membuktikan cakupan seluruh 17 aturan.
# Urutan diagnosis adalah urutan peringkat, bukan urutan kode kesimpulan.
EXTRA = [
    ({'F01': 'N'}, ['K01']),
    ({'F01': 'Y', 'F02': 'N', 'F03': 'Y', 'F04': 'N'}, ['K04', 'K01']),
    (
        {'F01': 'Y', 'F02': 'Y', 'F05': 'N', 'F06': 'N', 'F07': 'Y'},
        ['K04', 'K02'],
    ),
    ({'F02': 'Y', 'F08': 'Y', 'F09': 'Y'}, ['K03']),
    ({'F05': 'Y', 'F11': 'N', 'F14': 'Y'}, ['K02']),
    ({'F05': 'Y', 'F11': 'N', 'F14': 'N', 'F15': 'Y'}, ['K04']),
    ({'F05': 'Y', 'F11': 'N', 'F14': 'N', 'F15': 'N', 'F13': 'N'}, ['K04']),
]


def ids(result):
    return [diagnosis['id'] for diagnosis in result['diagnoses']]


class EngineTests(unittest.TestCase):
    def test_six_cases(self):
        for case in CASES:
            with self.subTest(case=case['id']):
                result = infer(case['answers'], KB)
                self.assertEqual(ids(result), case['expected'])
                self.assertEqual(result['status'], case['status'])
                if result['diagnoses']:
                    self.assertEqual(result['primary']['id'], case['expected'][0])
                    self.assertEqual(result['primary']['role'], 'primary')

    def test_all_rules(self):
        fired = set()
        for answers, expected in (
            [(case['answers'], case['expected']) for case in CASES] + EXTRA
        ):
            result = infer(answers, KB)
            self.assertEqual(ids(result), expected)
            fired.update(rule['id'] for rule in result['trace'])
        self.assertEqual(fired, {rule['id'] for rule in KB['rules']})
        self.assertEqual(len(fired), 17)

    def test_unknown_types_are_not_no(self):
        for answers in ({}, {'F01': 'U'}, {'F01': 'C'}, {'F01': 'A'}):
            self.assertEqual(ids(infer(answers, KB)), [])
        self.assertEqual(
            infer({'F05': 'Y', 'F11': 'U'}, KB)['status'],
            'undetermined',
        )
        self.assertEqual(
            infer(
                {'F05': 'Y', 'F11': 'N', 'F14': 'U', 'F12': 'Y'}, KB
            )['status'],
            'partial',
        )

        result = infer(
            {'F01': 'U', 'F02': 'C', 'F03': 'A', 'F05': 'Y'}, KB
        )
        self.assertEqual(result['unknown_types']['U'], ['F01'])
        self.assertEqual(result['unknown_types']['C'], ['F02'])
        self.assertEqual(result['unknown_types']['A'], ['F03'])
        self.assertEqual(result['unknown'], ['F01', 'F02', 'F03'])
        self.assertEqual(result['known'], 1)
        self.assertEqual(
            result['unknown_type_labels'],
            {'U': 'belum dicek', 'C': 'tidak bisa dicek', 'A': 'tidak berlaku'},
        )

    def test_signal_quality_needs_visible_or_connected_context(self):
        # F08, F09, dan F10 saja tidak langsung menghasilkan K03.
        self.assertEqual(ids(infer({'F08': 'Y', 'F09': 'Y'}, KB)), [])
        self.assertEqual(ids(infer({'F08': 'Y', 'F10': 'Y'}, KB)), [])
        self.assertEqual(
            ids(infer({'F02': 'Y', 'F08': 'Y', 'F09': 'Y'}, KB)),
            ['K03'],
        )
        self.assertEqual(
            ids(infer({'F05': 'Y', 'F08': 'Y', 'F10': 'Y'}, KB)),
            ['K03'],
        )

    def test_ranking_strength_and_support_facts(self):
        result = infer(
            {'F01': 'Y', 'F02': 'N', 'F03': 'Y', 'F04': 'N'}, KB
        )
        self.assertEqual(ids(result), ['K04', 'K01'])
        self.assertEqual(result['primary']['id'], 'K04')
        self.assertEqual([item['id'] for item in result['alternatives']], ['K01'])
        self.assertEqual(
            [item['role'] for item in result['diagnoses']],
            ['primary', 'alternative'],
        )
        self.assertEqual(
            [item['rank'] for item in result['diagnoses']],
            [1, 2],
        )
        self.assertIn(
            result['primary']['strength'], {'kuat', 'sedang', 'lemah'}
        )
        self.assertTrue(result['primary']['rank_reason'])
        self.assertEqual(
            result['primary']['support_facts'],
            ['F01', 'F02', 'F03', 'F04'],
        )
        self.assertEqual([d['cf_percent'] for d in result['diagnoses']], [72, 56])

        unstable = infer({'F01': 'Y', 'F02': 'N'}, KB)
        self.assertEqual(unstable['primary']['id'], 'K01')
        self.assertEqual(unstable['primary']['strength'], 'sedang')
        self.assertEqual(unstable['primary']['cf_percent'], 56)
        stable = infer({'F01': 'N'}, KB)
        self.assertEqual(stable['primary']['strength'], 'sedang')
        self.assertEqual(stable['primary']['cf_percent'], 70)

    def test_missing_only_relevant_eligible_facts(self):
        self.assertEqual(
            infer({'F01': 'Y', 'F02': 'N'}, KB)['missing'],
            ['F03', 'F04'],
        )
        password = infer(
            {'F01': 'Y', 'F02': 'Y', 'F05': 'N', 'F06': 'Y'}, KB
        )
        self.assertNotIn('F07', password['missing'])
        self.assertEqual(password['missing'], ['F08'])  # kandidat sinyal tambahan dapat relevan

        partial = infer(CASES[5]['answers'], KB)
        self.assertTrue({'F12', 'F15'} <= set(partial['missing']))
        self.assertNotIn('F01', partial['missing'])
        self.assertNotIn('F02', partial['missing'])

        # Fakta yang sudah dijawab U tetap dapat menjadi missing relevan,
        # tetapi tidak ditanyakan ulang sebagai next question.
        skipped = {'F01': 'Y', 'F02': 'N', 'F03': 'U', 'F04': 'N'}
        self.assertEqual(infer(skipped, KB)['missing'], ['F03'])
        self.assertIsNone(next_question(skipped, 'missing', KB))
        self.assertIn(
            'belum dicek',
            next_question_info(skipped, 'missing', KB)['stop_reason'],
        )

    def test_next_question_exact_scenario_simulation(self):
        # F07 tidak mengubah hasil kata sandi; F08 boleh membedakan kandidat sinyal.
        password = {'F01': 'Y', 'F02': 'Y', 'F05': 'N', 'F06': 'Y'}
        self.assertNotEqual(next_question(password, 'connect', KB), 'F07')
        self.assertEqual(next_question(password, 'connect', KB), 'F08')

        # Contoh audit: sesudah sinyal lemah membaik dekat router, F01
        # tidak ditanyakan karena nilainya tersirat dan tidak mengubah hasil.
        signal = {'F02': 'Y', 'F08': 'Y', 'F09': 'Y'}
        self.assertNotEqual(next_question(signal, 'slow', KB), 'F01')
        self.assertEqual(next_question(signal, 'slow', KB), 'F05')

        # Pertanyaan gerbang tetap diajukan bila skenario lanjutannya dapat
        # mengubah hasil, walaupun jawaban langsungnya belum mengubah hasil.
        gateway = {'F01': 'Y', 'F02': 'Y', 'F05': 'Y', 'F11': 'Y'}
        info = next_question_info(gateway, 'slow', KB)
        self.assertEqual(info['next'], 'F08')
        self.assertEqual(info['why_dynamic']['candidates_distinguished'], ['K03'])
        self.assertEqual(
            info['why_dynamic']['if_yes']['immediate']['status'],
            'undetermined',
        )
        self.assertIn(
            'K03', info['why_dynamic']['if_yes']['possible']['diagnoses']
        )
        self.assertNotIn(
            'K03', info['why_dynamic']['if_no']['possible']['diagnoses']
        )
        self.assertIn('Jika Ya', info['why_dynamic']['text'])
        self.assertIn('Jika Tidak', info['why_dynamic']['text'])
        self.assertIsNone(info['stop_reason'])

        # Dampak setara diputuskan oleh urutan alur.
        self.assertEqual(
            next_question({'F01': 'Y', 'F02': 'N'}, 'missing', KB),
            'F03',
        )
        self.assertEqual(
            next_question(
                {'F01': 'Y', 'F02': 'N', 'F03': 'Y'}, 'missing', KB
            ),
            'F04',
        )
        stopped = next_question_info(
            {'F01': 'Y', 'F02': 'N', 'F03': 'N'}, 'missing', KB
        )
        self.assertIsNone(stopped['next'])
        self.assertIn('Tidak ada pertanyaan baru', stopped['stop_reason'])

    def test_cannot_check_stop_reason(self):
        answers = {'F05': 'Y', 'F11': 'N', 'F14': 'C', 'F08': 'N'}
        info = next_question_info(answers, 'internet', KB)
        self.assertIsNone(info['next'])
        self.assertIn('tidak bisa dicek', info['stop_reason'])
        self.assertIn('F14', info['stop_reason'])
        result = infer(answers, KB)
        self.assertEqual(result['audit']['cannot_check_relevant'], ['F14'])
        blocked_ids = {rule['id'] for rule in result['blocked_rules']}
        self.assertTrue({'R13', 'R14', 'R15', 'R16', 'R17'} <= blocked_ids)

    def test_audit_package(self):
        result = infer(CASES[5]['answers'], KB)
        audit = result['audit']
        self.assertTrue(result['kb_version'].startswith('sha256:'))
        self.assertEqual(audit['kb_version'], result['kb_version'])
        self.assertEqual(audit['kb_hash'], result['kb_hash'])
        self.assertEqual(len(audit['kb_hash']), 64)
        self.assertTrue(audit['pending_rules'])
        self.assertTrue(audit['blocked_rules'])
        self.assertIn('damped_rules', audit)
        self.assertIn('stop_reason', audit)
        self.assertEqual(audit['unknown_types']['U'], ['F12', 'F13', 'F15'])
        self.assertEqual(result['pending_rules'], audit['pending_rules'])
        self.assertEqual(result['blocked_rules'], audit['blocked_rules'])
        self.assertEqual(result['damped_rules'], audit['damped_rules'])

        # Aturan yang kesimpulannya sudah terdukung tanpa saran baru teredam.
        damped_case = infer(
            {
                'F01': 'Y',
                'F02': 'Y',
                'F05': 'N',
                'F06': 'Y',
            },
            KB,
        )
        self.assertIn(
            'R06',
            {rule['id'] for rule in damped_case['damped_rules']},
        )

    def test_contradictions_and_prerequisite_constraints(self):
        invalid_cases = [
            {'F01': 'N', 'F05': 'Y'},
            {'F05': 'N', 'F11': 'Y'},
            # F03 dan F04 hanya berlaku bila jaringan tujuan tidak terlihat.
            {'F02': 'Y', 'F03': 'Y'},
            {'F02': 'Y', 'F04': 'N'},
            # F06 dan F07 hanya berlaku bila laptop gagal tersambung.
            {'F05': 'Y', 'F06': 'N'},
            {'F05': 'Y', 'F07': 'N'},
            # F09 dan F10 memerlukan konteks sinyal dan sambungan.
            {'F02': 'N', 'F09': 'Y'},
            {'F05': 'N', 'F10': 'Y'},
            {'F02': 'N', 'F10': 'Y'},
            # F11 memerlukan laptop tersambung.
            {'F05': 'N', 'F11': 'N'},
            # F12, F13, F14, dan F15 memerlukan akses situs gagal dan
            # login jaringan tidak menghalangi, sesuai prasyarat masing-masing.
            {'F11': 'Y', 'F12': 'Y'},
            {'F11': 'N', 'F14': 'Y', 'F12': 'Y'},
            {'F11': 'Y', 'F13': 'Y'},
            {'F11': 'N', 'F14': 'N', 'F12': 'Y', 'F13': 'N'},
            {'F11': 'N', 'F14': 'N', 'F15': 'Y', 'F13': 'N'},
            {'F11': 'Y', 'F14': 'N'},
            {'F11': 'N', 'F14': 'Y', 'F15': 'Y'},
        ]
        for answers in invalid_cases:
            with self.subTest(answers=answers):
                result = infer(answers, KB)
                self.assertEqual(result['status'], 'invalid')
                self.assertTrue(result['conflicts'])
                self.assertEqual(result['diagnoses'], [])
                self.assertIsNone(next_question(answers, 'general', KB))

        with self.assertRaises(ValueError):
            infer({'F99': 'Y'}, KB)
        with self.assertRaises(ValueError):
            infer({'F01': True}, KB)
        with self.assertRaises(ValueError):
            infer({'F01': 'X'}, KB)
        with self.assertRaises(ValueError):
            next_question({}, 'alur-tidak-ada', KB)

    def test_trace_and_proof(self):
        result = infer(CASES[3]['answers'], KB)
        self.assertEqual(
            [rule['id'] for rule in result['diagnoses'][0]['proof']],
            ['R12', 'R15'],
        )
        self.assertEqual(
            result['diagnoses'][0]['sources'], ['S01', 'S05', 'S06']
        )

    def test_specificity_and_duplicate_support(self):
        result = infer(
            {'F01': 'Y', 'F02': 'Y', 'F05': 'N', 'F06': 'Y'}, KB
        )
        self.assertEqual(
            [rule['id'] for rule in result['trace']],
            ['R05', 'R07', 'R06'],
        )
        self.assertEqual(ids(result), ['K02'])
        self.assertTrue(result['diagnoses'][0]['specific_advice'])

    def test_order_invariance_and_fresh_memory(self):
        shuffled = copy.deepcopy(KB)
        random.Random(13).shuffle(shuffled['rules'])
        for answers, _expected in (
            [(case['answers'], case['expected']) for case in CASES] + EXTRA
        ):
            self.assertEqual(infer(answers, shuffled), infer(answers, KB))
        self.assertEqual(ids(infer({'F01': 'N'}, KB)), ['K01'])
        self.assertEqual(ids(infer({}, KB)), [])

    def test_question_flow(self):
        scenarios = [
            (
                'missing',
                {'F01': 'Y', 'F02': 'N', 'F03': 'Y', 'F04': 'N'},
            ),
            (
                'connect',
                {
                    'F01': 'Y',
                    'F02': 'Y',
                    'F05': 'N',
                    'F06': 'N',
                    'F07': 'Y',
                    'F08': 'Y',
                    'F09': 'Y',
                },
            ),
            (
                'internet',
                {
                    'F01': 'Y',
                    'F02': 'Y',
                    'F05': 'Y',
                    'F11': 'N',
                    'F14': 'N',
                    'F15': 'N',
                    'F12': 'U',
                    'F13': 'N',
                    'F08': 'Y',
                    'F09': 'N',
                    'F10': 'Y',
                },
            ),
        ]
        asked = set()
        for flow, vector in scenarios:
            answers = {}
            for _step in range(16):
                question = next_question(answers, flow, KB)
                if not question:
                    break
                self.assertNotIn(question, answers)
                asked.add(question)
                answers[question] = vector.get(question, 'U')
            self.assertIsNone(next_question(answers, flow, KB))
            self.assertNotEqual(infer(answers, KB)['status'], 'invalid')
        self.assertTrue({'F01','F02','F03','F04','F05','F06','F07','F11','F12','F13','F14','F15'} <= asked)

    def test_generic_engine(self):
        knowledge = {
            'facts': [{'id': 'A'}],
            'rules': [
                {
                    'id': '1',
                    'premises': [{'fact': 'A', 'value': 'Y'}],
                    'conclusion': 'B',
                    'sources': ['S'],
                }
            ],
            'conclusions': [{'id': 'B', 'kind': 'final'}],
            'constraints': [],
        }
        result = infer({'A': 'Y'}, knowledge)
        self.assertEqual(ids(result), ['B'])
        self.assertEqual(result['primary']['support_facts'], ['A'])
        self.assertEqual(result['primary']['strength'], 'sedang')
        self.assertEqual(result['primary']['cf_percent'], 70)

    def test_knowledge_schema(self):
        self.assertTrue(validate_knowledge(KB))
        broken = copy.deepcopy(KB)
        broken['rules'][0]['sources'] = []
        with self.assertRaises(ValueError):
            validate_knowledge(broken)

        with_unknown_types = copy.deepcopy(KB)
        with_unknown_types['facts'][1]['when'] = [['F01:Y|U|C|A']]
        self.assertTrue(validate_knowledge(with_unknown_types))

    def test_selective_uncertainty_only_ambiguous_facts(self):
        ambiguous = [f['id'] for f in KB['facts'] if f['ambiguous']]
        self.assertEqual(ambiguous, ['F08', 'F09', 'F10'])
        for fact in KB['facts']:
            self.assertTrue(fact['certainty_reason'])
        with self.assertRaises(ValueError):
            infer({'F01': 'YR'}, KB)
        with self.assertRaises(ValueError):
            infer({'F11': 'NR'}, KB)
        result = infer(
            {'F01': 'Y', 'F02': 'Y', 'F05': 'Y', 'F08': 'YR', 'F10': 'YR'}, KB
        )
        self.assertEqual(ids(result), ['K03'])
        self.assertIsNone(result['primary'])
        self.assertEqual(result['top_candidate']['cf_percent'], 44)
        self.assertEqual(result['top_candidate']['strength'], 'lemah')
        self.assertFalse(result['top_candidate']['is_primary'])
        self.assertEqual(result['status'], 'partial')

    def test_cf_ranked_multiple_conclusions(self):
        result = infer(
            {
                'F02': 'Y', 'F05': 'Y', 'F08': 'YR', 'F10': 'YR',
                'F11': 'N', 'F14': 'N', 'F12': 'Y',
            }, KB
        )
        self.assertEqual(ids(result), ['K04', 'K03'])
        self.assertEqual([d['cf_percent'] for d in result['diagnoses']], [72, 44])
        self.assertEqual(result['status'], 'diagnosed')
        for diagnosis in result['diagnoses']:
            self.assertTrue(diagnosis['cf_calculation'])
            self.assertTrue(diagnosis['cf_combination'])
            self.assertIn('opposing_facts', diagnosis)
            self.assertTrue(diagnosis['advice'] or diagnosis['specific_advice'])
        password = infer(
            {'F01': 'Y', 'F02': 'Y', 'F05': 'N', 'F06': 'Y'}, KB
        )
        self.assertEqual(password['primary']['cf_percent'], 90)
        self.assertEqual(password['primary']['strength'], 'kuat')
        self.assertEqual(next_question(
            {'F01': 'Y', 'F02': 'Y', 'F05': 'N', 'F06': 'Y'}, 'connect', KB
        ), 'F08')

    def test_cf_sensitivity_uncertain_weight(self):
        import engine
        answers = {
            'F02': 'Y', 'F05': 'Y', 'F08': 'YR', 'F10': 'YR',
            'F11': 'N', 'F14': 'N', 'F12': 'Y',
        }
        original = engine.UNCERTAIN_CF
        try:
            percents = []
            for weight in (0.6, 0.7, 0.8):
                engine.UNCERTAIN_CF = weight
                engine._SIMULATION_CACHE.clear()
                result = infer(answers, KB)
                self.assertEqual(ids(result), ['K04', 'K03'])
                self.assertEqual(result['primary']['id'], 'K04')
                percents.append(result['diagnoses'][1]['cf_percent'])
            self.assertEqual(percents, [38, 44, 50])
        finally:
            engine.UNCERTAIN_CF = original
            engine._SIMULATION_CACHE.clear()

    def test_rule_cf_table(self):
        self.assertEqual(len(KB['rules']), 17)
        for rule in KB['rules']:
            self.assertIn(rule['cf'], {0.7, 0.8, 0.9, 0.95})
            self.assertTrue(rule['cf_reason'])


    def test_all_yes_no_space_is_sane(self):
        # Seluruh ruang Y dan N untuk 15 fakta: 32768 kombinasi.
        # Kombinasi cabang yang saling meniadakan menjadi invalid hanya
        # karena constraint, tanpa crash dan tanpa diagnosis tidak sah.
        fact_ids = [fact['id'] for fact in KB['facts']]
        final_ids = {
            conclusion['id']
            for conclusion in KB['conclusions']
            if conclusion['kind'] == 'final'
        }
        from engine import _prepare, _core
        prepared = _prepare(KB)
        checked = 0
        for values in itertools.product(('Y', 'N'), repeat=len(fact_ids)):
            answers = dict(zip(fact_ids, values))
            result = _core(answers, prepared)
            checked += 1
            if result['status'] not in {
                'diagnosed', 'partial', 'undetermined', 'invalid'
            }:
                self.fail(f'Status tidak sah untuk {answers}: {result["status"]}')
            if not set(ids(result)) <= final_ids:
                self.fail(f'Diagnosis tidak sah untuk {answers}: {ids(result)}')
            matching_constraints = [
                constraint
                for constraint in KB['constraints']
                if all(
                    answers[premise['fact']] == premise['value']
                    for premise in constraint['premises']
                )
            ]
            if result['status'] == 'invalid':
                if not result['conflicts'] or not matching_constraints:
                    self.fail(f'Invalid tanpa constraint untuk {answers}')
                for conflict in result['conflicts']:
                    if not all(
                        answers[premise['fact']] == premise['value']
                        for premise in conflict['premises']
                    ):
                        self.fail(f'Constraint tidak cocok untuk {answers}')
            elif matching_constraints:
                self.fail(f'Constraint terlewat untuk {answers}')
        self.assertEqual(checked, 32768)


if __name__ == '__main__':
    unittest.main()
