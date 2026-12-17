import unittest,json,random,copy
from pathlib import Path
from engine import load_knowledge,validate_knowledge,infer,next_question
KB=load_knowledge(); CASES=json.loads((Path(__file__).parent/'cases.json').read_text())
EXTRA=[({'F01':'N'},['K01']),({'F01':'Y','F02':'N','F03':'Y','F04':'N'},['K01','K04']),({'F01':'Y','F02':'Y','F05':'N','F06':'N','F07':'Y'},['K02','K04']),({'F08':'Y','F09':'Y'},['K03']),({'F05':'Y','F11':'N','F14':'Y'},['K02']),({'F05':'Y','F11':'N','F14':'N','F15':'Y'},['K04']),({'F05':'Y','F11':'N','F14':'N','F15':'N','F13':'N'},['K04'])]
def ids(r):return [d['id'] for d in r['diagnoses']]
class EngineTests(unittest.TestCase):
 def test_six_cases(self):
  for c in CASES:
   with self.subTest(c=c['id']):
    r=infer(c['answers'],KB);self.assertEqual(ids(r),c['expected']);self.assertEqual(r['status'],c['status'])
 def test_all_rules(self):
  fired=set()
  for a,e in [(c['answers'],c['expected']) for c in CASES]+EXTRA:
   r=infer(a,KB);self.assertEqual(ids(r),e);fired.update(x['id'] for x in r['trace'])
  self.assertEqual(fired,{r['id'] for r in KB['rules']})
 def test_unknown_and_empty(self):
  for a in ({},{'F01':'U'},{'F05':'Y','F11':'U'}):self.assertEqual(ids(infer(a,KB)),[])
  self.assertEqual(infer({'F05':'Y','F11':'N','F14':'U','F12':'Y'},KB)['status'],'partial')
 def test_contradictions(self):
  self.assertEqual(infer({'F01':'N','F05':'Y'},KB)['status'],'invalid')
  self.assertEqual(infer({'F05':'N','F11':'Y'},KB)['status'],'invalid')
  with self.assertRaises(ValueError):infer({'F99':'Y'},KB)
  with self.assertRaises(ValueError):infer({'F01':True},KB)
 def test_trace_and_proof(self):
  r=infer(CASES[3]['answers'],KB);self.assertEqual([x['id'] for x in r['diagnoses'][0]['proof']],['R12','R15'])
  self.assertEqual(r['diagnoses'][0]['sources'],['S01','S05','S06'])
 def test_specificity_and_duplicate_support(self):
  r=infer({'F01':'Y','F02':'Y','F05':'N','F06':'Y'},KB)
  self.assertEqual([x['id'] for x in r['trace']],['R05','R07','R06']);self.assertEqual(ids(r),['K02']);self.assertTrue(r['diagnoses'][0]['specific_advice'])
 def test_order_invariance_and_fresh_memory(self):
  k=copy.deepcopy(KB);random.Random(13).shuffle(k['rules'])
  for a,e in [(c['answers'],c['expected']) for c in CASES]+EXTRA:self.assertEqual(infer(a,k),infer(a,KB))
  self.assertEqual(ids(infer({'F01':'N'},KB)),['K01']);self.assertEqual(ids(infer({},KB)),[])
 def test_question_flow(self):
  scenarios=[('missing',{'F01':'Y','F02':'N','F03':'Y','F04':'N'}),('connect',{'F01':'Y','F02':'Y','F05':'N','F06':'N','F07':'Y','F08':'Y','F09':'Y'}),('internet',{'F01':'Y','F02':'Y','F05':'Y','F11':'N','F14':'N','F15':'N','F12':'U','F13':'N','F08':'Y','F09':'N','F10':'Y'})]
  asked=set()
  for flow,vec in scenarios:
   a={}
   for _ in range(16):
    q=next_question(a,flow,KB)
    if not q:break
    self.assertNotIn(q,a);asked.add(q);a[q]=vec.get(q,'U')
   self.assertIsNone(next_question(a,flow,KB));self.assertNotEqual(infer(a,KB)['status'],'invalid')
  self.assertEqual(asked,{f['id'] for f in KB['facts']})
 def test_generic_engine(self):
  k={'facts':[{'id':'A'}],'rules':[{'id':'1','premises':[{'fact':'A','value':'Y'}],'conclusion':'B','sources':['S']}],'conclusions':[{'id':'B','kind':'final'}],'constraints':[]}
  self.assertEqual(ids(infer({'A':'Y'},k)),['B'])
 def test_knowledge_schema(self):
  self.assertTrue(validate_knowledge(KB)); k=copy.deepcopy(KB);k['rules'][0]['sources']=[]
  with self.assertRaises(ValueError):validate_knowledge(k)
if __name__=='__main__': unittest.main()
