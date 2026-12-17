"""Regression and independent model checking for v1.3, stdlib only."""
import copy
import itertools
import json
import unittest
from pathlib import Path
from decimal import Decimal, ROUND_HALF_EVEN
import engine

KB = engine.load_knowledge()
FACTS = {f['id']: f for f in KB['facts']}
RULES = KB['rules']
ORDER = ['F01','F02','F03','F04','F05','F06','F07','F08','F09','F10','F11','F14','F12','F15','F13']
BASE = {'Y':'Y','N':'N','YR':'Y','NR':'N'}
D = Decimal
Q = D('0.0001')


def oracle(answers):
    """Independent recursive graph evaluator, not engine._core or its closure."""
    base = {f: BASE[v] for f,v in answers.items() if v in BASE}
    if any(all(base.get(p['fact']) == p['value'] for p in c['premises']) for c in KB['constraints']):
        return 'invalid', {}, set()
    scores = {}
    fired = set()
    def score(cid):
        if cid in scores:
            return scores[cid]
        combined = D(0)
        for r in sorted((r for r in RULES if r['conclusion'] == cid),key=lambda r:r['id']):
            premise_scores = []
            for p in r['premises']:
                f,expected = p['fact'],p['value']
                if f in FACTS:
                    if base.get(f) != expected: break
                    premise_scores.append(D('0.7') if answers[f] in ('YR','NR') else D(1))
                else:
                    v=score(f)
                    if not v: break
                    premise_scores.append(v)
            else:
                fired.add(r['id'])
                contribution = (min(premise_scores)*D(str(r['cf']))).quantize(Q,rounding=ROUND_HALF_EVEN)
                combined=(combined+contribution*(1-combined)).quantize(Q,rounding=ROUND_HALF_EVEN)
        scores[cid]=combined
        return combined
    for c in KB['conclusions']: score(c['id'])
    scores={cid:v for cid,v in scores.items() if v}
    status='diagnosed' if any(cid.startswith('K') and v>=D('.5') for cid,v in scores.items()) else 'partial' if any(cid.startswith('I') or v>=D('.35') for cid,v in scores.items()) else 'undetermined'
    return status,scores,fired


def completed_vectors():
    """All branch-respecting completed forms: Y/N, U/C, and YR/NR when ambiguous; A for ineligible facts."""
    a={}
    def walk(i):
        if i==len(ORDER):
            yield dict(a);return
        f=FACTS[ORDER[i]]
        eligible=not f['when'] or any(all((BASE.get(a.get(dep),a.get(dep))) in vals.split('|') for dep,vals in (cond.split(':',1) for cond in clause)) for clause in f['when'])
        values = (('Y','N','YR','NR','U','C') if f['ambiguous'] else ('Y','N','U','C')) if eligible else ('A',)
        for v in values:
            a[f['id']]=v;yield from walk(i+1)
        del a[f['id']]
    yield from walk(0)


class CFRevisionTests(unittest.TestCase):
    def test_exact_main_values(self):
        cases=json.loads((Path(__file__).parent/'cases.json').read_text())
        for case,value in zip(cases,[.56,.8964,.63,.72,.76,.8]):
            r=engine.infer(case['answers'],KB)
            self.assertEqual((r['primary'] or r['findings'][0])['cf'],value)

    def test_weak_candidate_no_primary(self):
        r=engine.evaluate({'F01':'Y','F02':'Y','F05':'Y','F08':'YR','F09':'N','F10':'YR','F11':'Y'},'slow',KB)
        self.assertEqual(r['status'],'partial');self.assertIsNone(r['primary'])
        self.assertEqual(r['top_candidate']['cf'],.441);self.assertEqual(r['top_candidate']['role'],'leading_candidate')
        self.assertIsNone(r['next'])

    def test_alternative_crosses_strength_threshold(self):
        a={'F02':'Y','F05':'Y','F08':'YR','F10':'YR','F11':'N','F14':'N','F12':'Y','F15':'N'}
        r=engine.evaluate(a,'internet',KB)
        self.assertEqual(r['next'],'F09')
        self.assertEqual([x['cf'] for x in r['diagnoses']],[.72,.441])
        after=engine.evaluate({**a,'F09':'Y'},'internet',KB)
        self.assertEqual([x['cf'] for x in after['diagnoses']],[.72,.6042])
        self.assertEqual(after['diagnoses'][1]['strength'],'sedang')
        self.assertEqual(set(r['why_dynamic']['branches']),{'Y','N','YR','NR'})

    def test_unknown_parent_can_be_resolved_in_simulation(self):
        p=engine._prepare(KB)
        for a,parent,child in [({'F01':'Y','F02':'U'},'F02','F03'),({'F01':'U'},'F01','F02')]:
            sim=engine._simulate(a,p)
            self.assertTrue(any(x.get(parent)=='N' and x.get(child) in ('Y','N') for x,sig in sim['completions']) if parent=='F02' else any(x.get(parent)=='Y' and x.get(child) in ('Y','N') for x,sig in sim['completions']))
            # U stays unknown in actual memory.
            self.assertNotIn((parent,'N'),engine._core(a,p)['memory'])

    def test_ragu_directions_and_unknown_all_343(self):
        p=engine._prepare(KB)
        counts={}
        for v in itertools.product(engine.ANSWER_VALUES,repeat=3):
            a={'F01':'Y','F02':'Y','F05':'Y',**dict(zip(('F08','F09','F10'),v))}
            r=engine._core(a,p);status,scores,fired=oracle(a)
            self.assertEqual(r['status'],status)
            self.assertEqual({x['id'] for x in r['trace']},fired)
            for c in r['diagnoses']+r['findings']:self.assertAlmostEqual(c['cf'],float(scores[c['id']]),places=4)
            counts[status]=counts.get(status,0)+1
        self.assertEqual(sum(counts.values()),343)
        print('AMBIGUOUS_343',json.dumps(counts,sort_keys=True))

    def test_complete_branch_space_against_oracle(self):
        p=engine._prepare(KB);counts={};coverage=set();total=0
        for a in completed_vectors():
            r=engine._core(a,p);status,scores,fired=oracle(a)
            self.assertEqual(r['status'],status,a)
            self.assertEqual({x['id'] for x in r['trace']},fired,a)
            actual={x['id']:x['cf'] for x in r['diagnoses']+r['findings']+r['below_threshold']}
            self.assertEqual(set(actual),set(scores),a)
            for k,v in actual.items():self.assertAlmostEqual(v,float(scores[k]),places=4,msg=str(a))
            if status=='diagnosed':self.assertTrue(r['diagnoses'][0]['is_primary'])
            elif r['diagnoses']:self.assertFalse(r['diagnoses'][0]['is_primary'])
            counts[status]=counts.get(status,0)+1;coverage.update(fired);total+=1
        self.assertGreater(total,1000);self.assertEqual(len(coverage),17)
        self.assertEqual(counts.get('invalid',0),0)
        print('BRANCH_SPACE',json.dumps({'total':total,'counts':counts,'rules':sorted(coverage)},sort_keys=True))

    def test_strong_signal_not_contradictory(self):
        for f in ('F09','F10'):
            for v in ('Y','N','YR','NR'):
                a={'F01':'Y','F02':'Y','F05':'Y','F08':'N',f:v}
                r=engine.infer(a,KB)
                self.assertNotEqual(r['status'],'invalid');self.assertNotIn('K03',[d['id'] for d in r['diagnoses']])

    def test_tie_explained(self):
        a={'F05':'Y','F11':'N','F14':'N','F12':'N','F15':'N','F13':'N'}
        r=engine.infer(a,KB)
        self.assertEqual([d['cf'] for d in r['diagnoses']],[.76,.76]);self.assertTrue(r['diagnoses'][1]['tied_with_leading']);self.assertIn('setara',r['diagnoses'][0]['rank_reason'])

    def test_proof_exact_intermediate_and_ragu(self):
        r=engine.infer({'F02':'Y','F05':'Y','F08':'YR','F09':'Y','F10':'YR'},KB)
        i=next(f for f in r['findings'] if f['id']=='I03');self.assertEqual(i['cf'],.8631)
        self.assertEqual(i['cf_combination'][-1]['combined_cf'],i['cf'])
        self.assertTrue(any(p['answer']=='YR' and p['cf']==.7 for rule in i['proof'] for p in rule['cf_contribution']['premise_cfs']))

    def test_navigation_cycle_and_duplicate_constraint(self):
        broken=copy.deepcopy(KB);broken['facts'][0]['when']=[['F02:Y']]
        with self.assertRaises(ValueError):engine.validate_knowledge(broken)
        broken=copy.deepcopy(KB);broken['constraints'].append(copy.deepcopy(broken['constraints'][0]))
        with self.assertRaises(ValueError):engine.validate_knowledge(broken)

    def test_cache_invalidated_on_knowledge_edit(self):
        kb=copy.deepcopy(KB);a={'F01':'N'};r=engine.infer(a,kb);kb['rules'][0]['cf']=.8
        changed=engine.infer(a,kb);self.assertNotEqual(r['kb_hash'],changed['kb_hash']);self.assertEqual(changed['primary']['cf'],.8)

    def test_binary_space_is_not_valid_case_coverage(self):
        valid=0
        for v in itertools.product(('Y','N'),repeat=len(FACTS)):
            a=dict(zip(FACTS,v))
            valid+=not any(all(a[p['fact']]==p['value'] for p in c['premises']) for c in KB['constraints'])
        self.assertEqual(valid,0)
