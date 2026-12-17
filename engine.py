"""Generic deterministic production-rule engine. No Wi-Fi-specific rules here."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent

def load_knowledge():
    return {n: json.loads((ROOT / 'knowledge' / f'{n}.json').read_text(encoding='utf-8'))
            for n in ('facts','rules','conclusions','sources','constraints','flows')}

def matches(premises, memory):
    return all((p['fact'],p['value']) in memory for p in premises)

def validate_knowledge(kb):
    facts = {f['id'] for f in kb['facts']}; conclusions = {c['id'] for c in kb['conclusions']}; sources = {s['id'] for s in kb['sources']}
    for name in ('facts','rules','conclusions','sources'):
        ids=[x['id'] for x in kb[name]]
        if len(ids)!=len(set(ids)): raise ValueError(f'Duplicate ID: {name}')
    if facts & conclusions: raise ValueError('Overlapping identifiers')
    signatures=set(); graph={c:set() for c in conclusions}
    for r in kb['rules']:
        if not r['premises'] or r['conclusion'] not in conclusions or not r['sources'] or not set(r['sources'])<=sources: raise ValueError(f'Invalid rule {r["id"]}')
        ps=[(p['fact'],p['value']) for p in r['premises']]
        if len({f for f,v in ps})!=len(ps) or any(f not in facts|conclusions or v not in ('Y','N') or (f in conclusions and v!='Y') for f,v in ps): raise ValueError(f'Invalid premises {r["id"]}')
        sig=(frozenset(ps),r['conclusion'])
        if sig in signatures: raise ValueError('Duplicate rule')
        signatures.add(sig)
        graph[r['conclusion']].update(f for f,v in ps if f in conclusions)
    def visit(n, path):
        if n in path: raise ValueError('Cyclic rules')
        for child in graph[n]: visit(child,path|{n})
    for n in graph: visit(n,set())
    for c in kb['constraints']:
        if not c['premises'] or any(p['fact'] not in facts or p['value'] not in ('Y','N') for p in c['premises']): raise ValueError('Invalid constraint')
    for f in kb['facts']:
        for clause in f['when']:
            for cond in clause:
                dep,values=cond.split(':')
                if dep not in facts or dep==f['id'] or not set(values.split('|'))<= {'Y','N','U'}: raise ValueError('Invalid navigation condition')
    for flow in kb['flows'].values():
        if len(flow['order'])!=len(facts) or set(flow['order'])!=facts: raise ValueError('Invalid flow')
    return True

def infer(answers, kb):
    valid={f['id'] for f in kb['facts']}
    if not isinstance(answers,dict) or any(f not in valid or v not in ('Y','N','U') for f,v in answers.items()):
        raise ValueError('Jawaban tidak valid.')
    memory={(f,v) for f,v in answers.items() if v in ('Y','N')}
    conflicts=[c for c in kb['constraints'] if matches(c['premises'],memory)]
    if conflicts: return {'status':'invalid','conflicts':conflicts,'diagnoses':[],'findings':[],'trace':[],'missing':[]}
    fired=set(); trace=[]
    while True:
        agenda=[r for r in kb['rules'] if r['id'] not in fired and matches(r['premises'],memory)]
        if not agenda: break
        r=min(agenda,key=lambda r:(-len(r['premises']),r['id']))
        fired.add(r['id']); memory.add((r['conclusion'],'Y')); trace.append(r)
    def proof(target):
        ids=set()
        def walk(t):
            for r in trace:
                if r['conclusion']==t and r['id'] not in ids:
                    ids.add(r['id'])
                    for p in r['premises']: walk(p['fact'])
        walk(target)
        return [r for r in trace if r['id'] in ids]
    diagnoses=[]; findings=[]
    for c in kb['conclusions']:
        if (c['id'],'Y') not in memory: continue
        if c['kind']=='intermediate': findings.append(c); continue
        rules=proof(c['id'])
        specific=list(dict.fromkeys(r['advice'] for r in rules if r.get('advice') and r['conclusion']==c['id']))
        diagnoses.append({**c,'proof':rules,'specific_advice':specific,'sources':sorted({s for r in rules for s in r['sources']})})
    # Identify unknown premises on otherwise compatible, partially supported rules.
    missing=set()
    for r in kb['rules']:
        if r['id'] in fired or not any((p['fact'],p['value']) in memory for p in r['premises']): continue
        if any((p['fact'],'N' if p['value']=='Y' else 'Y') in memory for p in r['premises']): continue
        if any(p['fact'] not in valid and (p['fact'],p['value']) not in memory for p in r['premises']): continue
        missing.update(p['fact'] for p in r['premises'] if p['fact'] in valid and answers.get(p['fact'],'U')=='U')
    return {'status':'diagnosed' if diagnoses else 'partial' if findings else 'undetermined','conflicts':[], 'diagnoses':diagnoses,'findings':findings,'trace':trace,'missing':sorted(missing),'known':len([1 for v in answers.values() if v!='U']),'unknown':sorted(f for f,v in answers.items() if v=='U')}

def next_question(answers, flow, kb):
    """Question routing only, not a diagnosis. No answer is inferred from a complaint."""
    facts={f['id']:f for f in kb['facts']}
    for fid in kb['flows'][flow]['order']:
        if fid in answers: continue
        conds=facts[fid]['when']
        if not conds or any(all((dep:=c.split(':')[0]) in answers and answers[dep] in c.split(':')[1].split('|') for c in clause) for clause in conds):
            return fid
    return None
