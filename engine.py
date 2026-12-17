"""Generic deterministic production-rule engine.

Nilai jawaban:
Y = Ya yakin, N = Tidak (yakin bahwa tidak), YR = Ya tapi ragu, NR = Tidak tapi ragu,
U = belum dicek, C = tidak bisa dicek, A = tidak berlaku.
YR dan NR hanya sah untuk fakta ambigu. Nilai U, C, dan A tidak pernah
dianggap Tidak. CF fakta yakin 1,0, ragu 0,7, belum tahu 0.

Engine ini tidak memuat aturan diagnosis khusus Wi-Fi. Peringkat,
fakta kurang yang relevan, dan pertanyaan berikutnya dihitung dari
simulasi skenario jawaban atas basis pengetahuan yang diberikan.
"""
from pathlib import Path
import hashlib
from functools import lru_cache
import json

ROOT = Path(__file__).resolve().parent
ANSWER_VALUES = ('Y', 'N', 'YR', 'NR', 'U', 'C', 'A')
BASE_VALUES = {'YR': 'Y', 'NR': 'N'}
KNOWN_VALUES = ('Y', 'N', 'YR', 'NR')
UNCERTAIN_CF = 0.7
CF_DISPLAY_THRESHOLD = 0.35
CF_DIAGNOSIS_THRESHOLD = 0.50
CF_STRONG_THRESHOLD = 0.75
UNKNOWN_VALUES = ('U', 'C', 'A')
UNKNOWN_LABELS = {
    'U': 'belum dicek',
    'C': 'tidak bisa dicek',
    'A': 'tidak berlaku',
}
_ZERO_IMPACT = (0, 0, 0, 0, 0, 0)

_PREPARED_CACHE = {}
_SIMULATION_CACHE = {}


def _base_value(value):
    return BASE_VALUES.get(value, value)


def _answer_cf(value):
    if value in ('Y', 'N'):
        return 1.0
    if value in ('YR', 'NR'):
        return UNCERTAIN_CF
    return 0.0


def _combine_cf(first, second):
    return first + second * (1.0 - first)


def _cf_label(cf):
    if cf >= CF_STRONG_THRESHOLD:
        return 'kuat'
    if cf >= CF_DIAGNOSIS_THRESHOLD:
        return 'sedang'
    return 'lemah'


def _default_rule_cf(premise_count):
    return {1: 0.70, 2: 0.80, 3: 0.90}.get(premise_count, 0.95)


def load_knowledge():
    return {
        name: json.loads((ROOT / 'knowledge' / f'{name}.json').read_text(encoding='utf-8'))
        for name in ('facts', 'rules', 'conclusions', 'sources', 'constraints', 'flows')
    }


def matches(premises, memory):
    return all((premise['fact'], premise['value']) in memory for premise in premises)


def _canonical(value, key=None):
    """Bentuk kanonis untuk hash versi basis pengetahuan.

    Urutan daftar ber-ID, premis, sumber, dan constraint tidak mengubah
    versi. Urutan alur pertanyaan dan urutan saran tetap dipertahankan
    karena keduanya bermakna.
    """
    if isinstance(value, dict):
        return {name: _canonical(item, name) for name, item in sorted(value.items())}
    if isinstance(value, list):
        items = [_canonical(item, key) for item in value]
        if items and all(isinstance(item, dict) and 'id' in item for item in items):
            return sorted(items, key=lambda item: str(item['id']))
        if key == 'premises' and all(isinstance(item, dict) for item in items):
            return sorted(items, key=lambda item: (str(item.get('fact')), str(item.get('value'))))
        if key == 'sources' and all(isinstance(item, str) for item in items):
            return sorted(items)
        if key == 'constraints':
            return sorted(items, key=lambda item: json.dumps(item, sort_keys=True, ensure_ascii=False))
        return items
    return value


def _kb_hash(kb):
    payload = json.dumps(
        _canonical(kb), sort_keys=True, separators=(',', ':'), ensure_ascii=False
    ).encode('utf-8')
    return hashlib.sha256(payload).hexdigest()


def _parse_when(fact):
    clauses = []
    for clause in fact.get('when') or []:
        parsed = []
        for condition in clause:
            dependency, values = condition.split(':', 1)
            parsed.append((dependency, tuple(values.split('|'))))
        clauses.append(tuple(parsed))
    return tuple(clauses)


def _prepare(kb):
    cache_key = id(kb)
    kb_hash = _kb_hash(kb)
    cached = _PREPARED_CACHE.get(cache_key)
    if cached is not None and cached['kb'] is kb and cached['kb_hash'] == kb_hash:
        return cached
    if len(_PREPARED_CACHE) >= 8:
        _PREPARED_CACHE.clear()
        _SIMULATION_CACHE.clear()

    facts = list(kb.get('facts') or [])
    conclusions = list(kb.get('conclusions') or [])
    fact_by_id = {fact['id']: fact for fact in facts}
    conclusion_by_id = {conclusion['id']: conclusion for conclusion in conclusions}
    fact_ids = set(fact_by_id)
    conclusion_ids = set(conclusion_by_id)

    prepared_facts = {}
    for index, fact in enumerate(facts):
        prepared_facts[fact['id']] = {
            'id': fact['id'],
            'index': index,
            'when': _parse_when(fact),
            'ambiguous': bool(fact.get('ambiguous')),
            'original': fact,
        }

    depth_memo = {}

    def depth(fact_id, seen=()):
        if fact_id in depth_memo:
            return depth_memo[fact_id]
        if fact_id in seen or fact_id not in prepared_facts:
            return 0
        dependencies = {
            dependency
            for clause in prepared_facts[fact_id]['when']
            for dependency, _values in clause
            if dependency in prepared_facts
        }
        value = 0
        if dependencies:
            value = 1 + max(depth(dependency, seen + (fact_id,)) for dependency in dependencies)
        depth_memo[fact_id] = value
        return value

    variable_order = sorted(
        fact_by_id,
        key=lambda fact_id: (depth(fact_id), prepared_facts[fact_id]['index']),
    )

    rules = []
    for rule in kb.get('rules') or []:
        premises = tuple((premise['fact'], premise['value']) for premise in rule.get('premises') or [])
        rules.append({
            'id': rule['id'],
            'premises': premises,
            'premise_facts': tuple(fact for fact, _value in premises if fact in fact_ids),
            'premise_conclusions': tuple(fact for fact, _value in premises if fact in conclusion_ids),
            'conclusion': rule['conclusion'],
            'sources': tuple(rule.get('sources') or []),
            'advice': rule.get('advice') or '',
            'reason': rule.get('reason') or '',
            'specificity': len(premises),
            'cf': float(rule.get('cf', _default_rule_cf(len(premises)))),
            'cf_reason': rule.get('cf_reason') or '',
            'original': rule,
        })

    constraints = []
    for constraint in kb.get('constraints') or []:
        premises = tuple(
            (premise['fact'], premise['value'])
            for premise in constraint.get('premises') or []
        )
        constraints.append({'premises': premises, 'original': constraint})

    prepared = {
        'kb': kb,
        'kb_hash': kb_hash,
        'kb_version': f'sha256:{kb_hash}',
        'facts': facts,
        'fact_by_id': fact_by_id,
        'prepared_facts': prepared_facts,
        'fact_ids': fact_ids,
        'conclusions': conclusions,
        'conclusion_by_id': conclusion_by_id,
        'conclusion_ids': conclusion_ids,
        'rules': rules,
        'constraints': constraints,
        'flows': kb.get('flows') or {},
        'variable_order': variable_order,
    }
    _PREPARED_CACHE[cache_key] = prepared
    return prepared


def validate_knowledge(kb):
    facts = {fact['id'] for fact in kb.get('facts') or []}
    conclusions = {conclusion['id'] for conclusion in kb.get('conclusions') or []}
    sources = {source['id'] for source in kb.get('sources') or []}
    for name in ('facts', 'rules', 'conclusions', 'sources'):
        ids = [item['id'] for item in kb.get(name) or []]
        if len(ids) != len(set(ids)):
            raise ValueError(f'Duplicate ID: {name}')
    if facts & conclusions:
        raise ValueError('Overlapping identifiers')

    signatures = set()
    graph = {conclusion: set() for conclusion in conclusions}
    for rule in kb.get('rules') or []:
        if (
            not rule.get('premises')
            or rule.get('conclusion') not in conclusions
            or not rule.get('sources')
            or not set(rule['sources']) <= sources
        ):
            raise ValueError(f'Invalid rule {rule.get("id")}')
        premises = [(premise['fact'], premise['value']) for premise in rule['premises']]
        if (
            len({fact for fact, _value in premises}) != len(premises)
            or any(
                fact not in facts | conclusions
                or value not in ('Y', 'N')
                or (fact in conclusions and value != 'Y')
                for fact, value in premises
            )
        ):
            raise ValueError(f'Invalid premises {rule["id"]}')
        cf = rule.get('cf', _default_rule_cf(len(premises)))
        if not isinstance(cf, (int, float)) or isinstance(cf, bool) or not 0 < cf <= 1:
            raise ValueError(f'Invalid rule CF {rule["id"]}')
        signature = (frozenset(premises), rule['conclusion'])
        if signature in signatures:
            raise ValueError('Duplicate rule')
        signatures.add(signature)
        graph[rule['conclusion']].update(fact for fact, _value in premises if fact in conclusions)

    def visit(node, path):
        if node in path:
            raise ValueError('Cyclic rules')
        for child in graph[node]:
            visit(child, path | {node})

    for node in graph:
        visit(node, set())

    constraint_signatures = set()
    for constraint in kb.get('constraints') or []:
        if not constraint.get('premises') or any(
            premise['fact'] not in facts or premise['value'] not in ('Y', 'N')
            for premise in constraint['premises']
        ):
            raise ValueError('Invalid constraint')
        pairs = [(p['fact'], p['value']) for p in constraint['premises']]
        if len({f for f, _v in pairs}) != len(pairs) or frozenset(pairs) in constraint_signatures:
            raise ValueError('Duplicate or contradictory constraint')
        constraint_signatures.add(frozenset(pairs))

    nav_graph = {f: set() for f in facts}
    for fact in kb.get('facts') or []:
        if 'ambiguous' in fact and not isinstance(fact['ambiguous'], bool):
            raise ValueError('Invalid ambiguous flag')
        for clause in fact.get('when') or []:
            for condition in clause:
                dependency, values = condition.split(':', 1)
                if (
                    dependency not in facts
                    or dependency == fact['id']
                    or not set(values.split('|')) <= {'Y', 'N', 'U', 'C', 'A'}
                ):
                    raise ValueError('Invalid navigation condition')
                nav_graph[fact['id']].add(dependency)
    def visit_nav(node, path):
        if node in path: raise ValueError('Cyclic navigation')
        for dependency in nav_graph[node]: visit_nav(dependency, path | {node})
    for node in nav_graph: visit_nav(node, set())

    for flow in (kb.get('flows') or {}).values():
        if len(flow.get('order') or []) != len(facts) or set(flow['order']) != facts:
            raise ValueError('Invalid flow')
    return True


def _validate_answers(answers, prepared):
    if not isinstance(answers, dict) or any(
        fact not in prepared['fact_ids']
        or value not in ANSWER_VALUES
        or (
            value in ('YR', 'NR')
            and not prepared['prepared_facts'][fact]['ambiguous']
        )
        for fact, value in answers.items()
    ):
        raise ValueError('Jawaban tidak valid.')


def _proof(target, fired_rules):
    proof_ids = set()
    stack = [target]
    while stack:
        current = stack.pop()
        for rule in fired_rules:
            if rule['conclusion'] == current and rule['id'] not in proof_ids:
                proof_ids.add(rule['id'])
                stack.extend(fact for fact, _value in rule['premises'])
    return [rule for rule in fired_rules if rule['id'] in proof_ids]


def _compute_cf(fired_rules, answers, prepared):
    contributions = {}
    conclusion_cf = {}
    for _round in range(len(fired_rules) + 2):
        new_contributions = {}
        for rule in fired_rules:
            premise_cfs = []
            for fact, value in rule['premises']:
                if fact in prepared['fact_ids']:
                    cf = _answer_cf(answers.get(fact))
                else:
                    cf = conclusion_cf.get(fact, 0.0)
                premise_cfs.append({'fact': fact, 'value': value, 'answer': answers.get(fact, 'derived'), 'cf': round(cf, 4)})
            weakest = min((item['cf'] for item in premise_cfs), default=0.0)
            new_contributions[rule['id']] = {
                'rule': rule['id'],
                'conclusion': rule['conclusion'],
                'rule_cf': rule['cf'],
                'premise_cfs': premise_cfs,
                'weakest_premise_cf': round(weakest, 4),
                'contribution': round(weakest * rule['cf'], 4),
            }
        new_conclusion_cf = {}
        for rule_id in sorted(new_contributions):
            item = new_contributions[rule_id]
            current = new_conclusion_cf.get(item['conclusion'], 0.0)
            new_conclusion_cf[item['conclusion']] = round(
                _combine_cf(current, item['contribution']), 4
            )
        if new_contributions == contributions and new_conclusion_cf == conclusion_cf:
            break
        contributions = new_contributions
        conclusion_cf = new_conclusion_cf
    return conclusion_cf, contributions


def _combination_steps(target, contributions):
    steps = []
    combined = 0.0
    for rule_id in sorted(contributions):
        item = contributions[rule_id]
        if item['conclusion'] != target:
            continue
        combined = round(_combine_cf(combined, item['contribution']), 4)
        steps.append({'rule': rule_id, 'contribution': item['contribution'],
                      'combined_cf': combined, 'combined_percent': round(combined * 100)})
    return steps


def _diagnoses_and_findings(memory, fired_rules, prepared, answers=None):
    answers = answers or {}
    conclusion_cf, contributions = _compute_cf(fired_rules, answers, prepared)
    diagnoses = []
    findings = []
    below_threshold = []
    memory_values = dict(memory)
    for conclusion in prepared['conclusions']:
        if (conclusion['id'], 'Y') not in memory:
            continue
        proof = _proof(conclusion['id'], fired_rules)
        support_facts = sorted({
            fact
            for rule in proof
            for fact in rule['premise_facts']
        })
        if conclusion.get('kind') == 'intermediate':
            cf = conclusion_cf.get(conclusion['id'], 0.0)
            findings.append({
                **conclusion,
                'cf': cf,
                'cf_percent': round(cf * 100),
                'strength': _cf_label(cf),
                'cf_combination': _combination_steps(conclusion['id'], contributions),
                'proof': [
                    {**rule['original'], 'cf_contribution': contributions.get(rule['id'])}
                    for rule in proof
                ],
                'support_facts': support_facts,
            })
            continue

        direct_rules = [rule for rule in proof if rule['conclusion'] == conclusion['id']]
        specific_advice = list(dict.fromkeys(
            rule['advice'] for rule in direct_rules if rule['advice']
        ))
        max_specificity = max((rule['specificity'] for rule in direct_rules), default=0)
        min_direct_rule = min((rule['id'] for rule in direct_rules), default='')
        cf = conclusion_cf.get(conclusion['id'], 0.0)
        cf_calculation = [
            contributions[rule['id']]
            for rule in sorted(direct_rules, key=lambda item: item['id'])
            if rule['id'] in contributions
        ]
        combination_steps = []
        combined = 0.0
        for item in cf_calculation:
            combined = round(_combine_cf(combined, item['contribution']), 4)
            combination_steps.append({
                'rule': item['rule'],
                'contribution': item['contribution'],
                'combined_cf': combined,
                'combined_percent': round(combined * 100),
            })
        opposing_facts = []
        for rule in prepared['rules']:
            if rule['conclusion'] != conclusion['id']:
                continue
            for fact, value in rule['premises']:
                if fact in prepared['fact_ids'] and _base_value(answers.get(fact)) in ('Y', 'N') and _base_value(answers.get(fact)) != value:
                    opposing_facts.append({
                        'fact': fact,
                        'value': answers.get(fact),
                        'expected': value,
                        'rule': rule['id'],
                    })
        diagnosis = {
            **conclusion,
            'cf': cf,
            'cf_percent': round(cf * 100),
            'cf_display': format(cf * 100, '.2f').rstrip('0').rstrip('.') if _cf_label(cf) != _cf_label(round(cf * 100) / 100) else str(round(cf * 100)),
            'strength': _cf_label(cf),
            'strength_reason': (
                f"CF {cf * 100:.2f} persen masuk label {_cf_label(cf)} "
                f"(kuat mulai {round(CF_STRONG_THRESHOLD * 100)} persen, "
                f"sedang mulai {round(CF_DIAGNOSIS_THRESHOLD * 100)} persen, "
                f"tampil mulai {round(CF_DISPLAY_THRESHOLD * 100)} persen)."
            ),
            'cf_calculation': cf_calculation,
            'cf_combination': combination_steps,
            'opposing_facts': opposing_facts,
            'proof': [
                {**rule['original'], 'cf_contribution': contributions.get(rule['id'])}
                for rule in proof
            ],
            'specific_advice': specific_advice,
            'sources': sorted({source for rule in proof for source in rule['sources']}),
            'support_facts': support_facts,
            'support_fact_values': {
                fact: answers[fact] for fact in support_facts if fact in answers
            },
            '_max_specificity': max_specificity,
            '_direct_rule_ids': [rule['id'] for rule in direct_rules],
            '_min_direct_rule': min_direct_rule,
            '_proof_rule_count': len(proof),
        }
        diagnosis['_sort_key'] = (
            -cf,
            -max_specificity,
            -len(support_facts),
            -len(specific_advice),
            -len(proof),
            min_direct_rule,
            conclusion['id'],
        )
        if cf >= CF_DISPLAY_THRESHOLD:
            diagnoses.append(diagnosis)
        else:
            below_threshold.append({
                'id': conclusion['id'],
                'name': conclusion.get('name', conclusion['id']),
                'cf': cf,
                'cf_percent': round(cf * 100),
            })

    diagnoses.sort(key=lambda diagnosis: diagnosis['_sort_key'])
    for index, diagnosis in enumerate(diagnoses, start=1):
        diagnosis['rank'] = index
        diagnosis['is_primary'] = index == 1 and diagnosis['cf'] >= CF_DIAGNOSIS_THRESHOLD
        diagnosis['role'] = ('primary' if diagnosis['is_primary'] else 'leading_candidate' if index == 1 else 'alternative')
        diagnosis['meets_diagnosis_threshold'] = diagnosis['cf'] >= CF_DIAGNOSIS_THRESHOLD
        diagnosis['tied_with_leading'] = index > 1 and diagnosis['cf'] == diagnoses[0]['cf']
    return diagnoses, findings, below_threshold


def _signature(status, diagnoses, findings):
    """Perubahan bermakna: kandidat, kelas bukti, saran dan CF teratas.

    Selisih kecil CF kandidat alternatif dalam kelas yang sama tidak
    memperpanjang konsultasi. Urutan kandidat dan perpindahan kelas tetap diuji.
    """
    top = diagnoses[0] if diagnoses else None
    return (
        status,
        top['id'] if status == 'diagnosed' and top else None,
        tuple(d['id'] for d in diagnoses),
        tuple(f['id'] for f in findings) if not diagnoses else (),
        tuple((d['id'], tuple(sorted(d['specific_advice']))) for d in diagnoses),
        top['cf_percent'] if top else None,
        tuple((d['id'], d['strength']) for d in diagnoses),
    )


def _closure(memory, prepared):
    memory = set(memory)
    while True:
        changed = False
        for rule in prepared['rules']:
            conclusion = (rule['conclusion'], 'Y')
            if conclusion not in memory and all(premise in memory for premise in rule['premises']):
                memory.add(conclusion)
                changed = True
        if not changed:
            break
    fired = [
        rule for rule in prepared['rules']
        if all(premise in memory for premise in rule['premises'])
    ]
    return memory, fired


# Pasangan anak dan prasyarat yang sengaja bukan kontradiksi: sinyal tidak
# lemah tetapi jarak atau kestabilan tetap dapat diamati (keputusan v1.3).
_PREREQUISITE_EXCEPTIONS = {('F09', 'F08'), ('F10', 'F08')}


def _prerequisite_conflicts(answers, prepared, existing):
    """Fakta hilir yang sudah dijawab tidak boleh mengandaikan prasyarat
    keras yang dinyatakan tidak terpenuhi atau tidak berlaku.

    Constraint berpasangan saja melewatkan rantai transitif, misalnya
    F01=N bersama F11=N, dan prasyarat bernilai A. Pemeriksaan ini memakai
    klausa when yang sama dengan kelayakan pertanyaan, kecuali pasangan
    pengecualian yang sudah diputuskan bukan kontradiksi.
    """
    seen = {
        tuple(sorted((p['fact'], p['value']) for p in c['premises']))
        for c in existing
    }
    conflicts = []

    def required_ancestors(fact_id, seen_facts=None):
        """Prasyarat keras transitif: nilai yang harus berlaku agar fakta
        ini dapat diperiksa, mengikuti klausa when ke hulu."""
        seen_facts = seen_facts or set()
        required = {}
        for clause in prepared['prepared_facts'][fact_id]['when']:
            for dependency, values in clause:
                if (fact_id, dependency) in _PREREQUISITE_EXCEPTIONS:
                    continue
                if 'Y' in values and 'N' not in values:
                    required[dependency] = 'Y'
                elif 'N' in values and 'Y' not in values:
                    required[dependency] = 'N'
                if dependency not in seen_facts:
                    seen_facts.add(dependency)
                    for anc, val in required_ancestors(dependency, seen_facts).items():
                        required.setdefault(anc, val)
        return required

    for fact_id in prepared['fact_ids']:
        if answers.get(fact_id) not in KNOWN_VALUES:
            continue
        for dependency, required_value in required_ancestors(fact_id).items():
            answer = answers.get(dependency)
            if answer != 'A' and not (
                answer in KNOWN_VALUES and _base_value(answer) != required_value
            ):
                continue
            premises = [
                {'fact': fact_id, 'value': _base_value(answers[fact_id])},
                {'fact': dependency, 'value': _base_value(answer)},
            ]
            key = tuple(sorted((p['fact'], p['value']) for p in premises))
            if key in seen:
                continue
            seen.add(key)
            if answer == 'A':
                message = (
                    f'{fact_id} sudah dijawab, tetapi prasyarat {dependency} '
                    'dinyatakan tidak berlaku. Periksa kembali kedua jawaban.'
                )
            else:
                message = (
                    f'{fact_id} sudah dijawab, tetapi prasyarat {dependency} '
                    'menyatakan pemeriksaan itu belum dapat dilakukan. '
                    'Periksa kembali kedua jawaban.'
                )
            conflicts.append({'premises': premises, 'message': message})
    return conflicts

def _core(answers, prepared):
    memory = {
        (fact, _base_value(value))
        for fact, value in answers.items() if value in KNOWN_VALUES
    }
    conflicts = [
        constraint['original']
        for constraint in prepared['constraints']
        if all(premise in memory for premise in constraint['premises'])
    ]
    conflicts.extend(_prerequisite_conflicts(answers, prepared, conflicts))
    if conflicts:
        return {
            'status': 'invalid',
            'conflicts': conflicts,
            'diagnoses': [],
            'findings': [],
            'below_threshold': [],
            'trace': [],
            'fired_rules': [],
            'memory': memory,
            'signature': ('invalid', None, (), (), (), None, ()),
        }

    # Agenda forward chaining dipertahankan persis: specificity terbesar
    # lebih dulu, lalu kode aturan terkecil. Tiap aturan menyala sekali.
    trace = []
    fired_ids = set()
    working_memory = set(memory)
    while True:
        agenda = [
            rule for rule in prepared['rules']
            if rule['id'] not in fired_ids
            and all(premise in working_memory for premise in rule['premises'])
        ]
        if not agenda:
            break
        rule = min(agenda, key=lambda item: (-item['specificity'], item['id']))
        fired_ids.add(rule['id'])
        working_memory.add((rule['conclusion'], 'Y'))
        trace.append(rule)

    diagnoses, findings, below_threshold = _diagnoses_and_findings(
        working_memory, trace, prepared, answers
    )
    status = (
        'diagnosed'
        if diagnoses and diagnoses[0]['cf'] >= CF_DIAGNOSIS_THRESHOLD
        else 'partial' if diagnoses or findings else 'undetermined'
    )
    _cf_map, contributions = _compute_cf(trace, answers, prepared)
    return {
        'status': status,
        'conflicts': [],
        'diagnoses': diagnoses,
        'findings': findings,
        'below_threshold': below_threshold,
        'trace': [
            {**rule['original'], 'cf_contribution': contributions.get(rule['id'])}
            for rule in trace
        ],
        'fired_rules': trace,
        'memory': working_memory,
        'signature': _signature(status, diagnoses, findings),
    }


def _simulate(answers, prepared):
    """Enumerasi skenario jawaban yakin, ragu, atau ditunda untuk fakta pending.

    Fakta pending adalah fakta belum dijawab atau bernilai U. Dalam satu
    skenario, fakta yang menjadi layak ditanyakan dijawab Y/N, YR/NR jika ambigu, atau U,
    sedangkan fakta yang tidak layak tetap tidak berlaku dalam skenario
    itu. Skenario yang melanggar constraint prasyarat dibuang. Nilai C
    dan A tetap tetap, sehingga tidak disimulasikan sebagai Ya atau Tidak.
    """
    cache_key = (id(prepared['kb']), prepared['kb_hash'], UNCERTAIN_CF, CF_DISPLAY_THRESHOLD, CF_DIAGNOSIS_THRESHOLD, CF_STRONG_THRESHOLD, tuple(sorted(answers.items())))
    cached = _SIMULATION_CACHE.get(cache_key)
    if cached is not None and cached['kb'] is prepared['kb']:
        return cached['summary']
    if len(_SIMULATION_CACHE) >= 64:
        _SIMULATION_CACHE.clear()

    variables = [
        fact_id for fact_id in prepared['variable_order']
        if answers.get(fact_id) not in KNOWN_VALUES + ('C', 'A')
    ]
    variable_set = set(variables)
    fixed = {
        fact: value for fact, value in answers.items()
        if value in KNOWN_VALUES + ('C', 'A')
    }
    assignment = {}
    signatures = set()
    signatures_by_variable = {
        fact_id: {v: set() for v in ('Y', 'N', 'YR', 'NR', 'U')} for fact_id in variables
    }
    fired_possible = set()
    completion_count = 0
    completions = []
    signature_cache = {}

    def known_value(fact_id):
        if fact_id in fixed:
            return _base_value(fixed[fact_id])
        if fact_id in assignment:
            return 'A' if assignment[fact_id] == 'X' else _base_value(assignment[fact_id])
        if fact_id in variable_set:
            return None
        return answers.get(fact_id)

    def eligibility_state(fact_id):
        clauses = prepared['prepared_facts'][fact_id]['when']
        if not clauses:
            return True
        clause_states = []
        for clause in clauses:
            state = True
            for dependency, values in clause:
                value = known_value(dependency)
                if value is None:
                    state = None
                elif value not in values:
                    state = False
                    break
            clause_states.append(state)
        if any(state is True for state in clause_states):
            return True
        if all(state is False for state in clause_states):
            return False
        return None

    def has_conflict():
        values = dict(fixed)
        values = {fact: _base_value(value) for fact, value in values.items()}
        values.update({
            fact: _base_value(value) for fact, value in assignment.items() if value in KNOWN_VALUES
        })
        return any(
            all(values.get(fact) == value for fact, value in constraint['premises'])
            for constraint in prepared['constraints']
        )

    def record_completion():
        nonlocal completion_count
        for fact_id, value in assignment.items():
            state = eligibility_state(fact_id)
            if value in KNOWN_VALUES + ('U',) and state is not True:
                return
            if value == 'X' and state is True:
                return
        memory = {
            (fact, _base_value(value))
            for fact, value in fixed.items() if value in KNOWN_VALUES
        }
        memory.update(
            (fact, _base_value(value)) for fact, value in assignment.items() if value in KNOWN_VALUES
        )
        memory, fired = _closure(memory, prepared)
        scenario_answers = dict(fixed)
        scenario_answers.update({
            fact: value for fact, value in assignment.items() if value in KNOWN_VALUES + ('U',)
        })
        # Signature depends only on fired rules and certainty of their user premises.
        # Opposing answers are audit metadata, not a numeric CF input.
        relevant_facts = {f for r in fired for f in r['premise_facts']}
        key = (tuple(sorted(r['id'] for r in fired)),
               tuple(sorted(f for f in relevant_facts if scenario_answers.get(f) in ('YR','NR'))))
        signature = signature_cache.get(key)
        if signature is None:
            diagnoses, findings, _below = _diagnoses_and_findings(memory, fired, prepared, scenario_answers)
            status = ('diagnosed' if diagnoses and diagnoses[0]['cf'] >= CF_DIAGNOSIS_THRESHOLD
                      else 'partial' if diagnoses or findings else 'undetermined')
            signature = _signature(status, diagnoses, findings)
            signature_cache[key] = signature
        completion_count += 1
        signatures.add(signature)
        completions.append((dict(assignment), signature))
        fired_possible.update(rule['id'] for rule in fired)
        for fact_id, value in assignment.items():
            if value in KNOWN_VALUES + ('U',):
                signatures_by_variable[fact_id][value].add(signature)

    def recurse(index):
        if index == len(variables):
            record_completion()
            return
        fact_id = variables[index]
        state = eligibility_state(fact_id)
        known_options = KNOWN_VALUES if prepared['prepared_facts'][fact_id]['ambiguous'] else ('Y', 'N')
        if state is True:
            options = known_options + ('U',)
        elif state is False:
            options = ('X',)
        else:
            options = known_options + ('U', 'X')
        for value in options:
            assignment[fact_id] = value
            if not has_conflict():
                recurse(index + 1)
            del assignment[fact_id]

    recurse(0)

    implied_facts = {}
    for fact_id, value_sets in signatures_by_variable.items():
        if (value_sets['Y'] or value_sets['YR']) and not (value_sets['N'] or value_sets['NR']):
            implied_facts[fact_id] = 'Y'
        elif (value_sets['N'] or value_sets['NR']) and not (value_sets['Y'] or value_sets['YR']):
            implied_facts[fact_id] = 'N'

    summary = {
        'variables': variables,
        'signatures': signatures,
        'signatures_by_variable': signatures_by_variable,
        'fired_possible': fired_possible,
        'completion_count': completion_count,
        'completions': completions,
        'implied_facts': implied_facts,
    }
    _SIMULATION_CACHE[cache_key] = {'kb': prepared['kb'], 'summary': summary}
    return summary


def _is_eligible(fact_id, answers, prepared, implied_facts):
    clauses = prepared['prepared_facts'][fact_id]['when']
    if not clauses:
        return True
    for clause in clauses:
        satisfied = True
        for dependency, values in clause:
            value = _base_value(answers.get(dependency, implied_facts.get(dependency)))
            if value is None or value not in values:
                satisfied = False
                break
        if satisfied:
            return True
    return False


@lru_cache(maxsize=8192)
def _signature_diff(first, second):
    ranking_diff = len(set(first[2]) ^ set(second[2]))
    if set(first[2]) == set(second[2]) and first[2] != second[2]:
        ranking_diff += 1
    first_strength, second_strength = dict(first[6]), dict(second[6])
    ranking_diff += sum(first_strength[k] != second_strength[k] for k in first_strength.keys() & second_strength.keys())
    first_advice = {
        (diagnosis, advice)
        for diagnosis, advice_items in first[4]
        for advice in advice_items
    }
    second_advice = {
        (diagnosis, advice)
        for diagnosis, advice_items in second[4]
        for advice in advice_items
    }
    # Urutan dampak: diagnosis utama, peringkat, saran spesifik, temuan,
    # lalu status. Status ditaruh terakhir karena perubahan status hampir
    # selalu sudah tercermin pada perubahan diagnosis atau temuan.
    cf_diff = 0
    if first[2] and second[2] and first[2][0] == second[2][0]:
        cf_diff = abs((first[5] or 0) - (second[5] or 0))
    return (
        1 if first[1] != second[1] else 0,
        ranking_diff,
        len(first_advice ^ second_advice),
        len(set(first[3]) ^ set(second[3])),
        1 if first[0] != second[0] else 0,
        cf_diff,
    )


def _set_impact(yes_signatures, no_signatures):
    if not yes_signatures or not no_signatures:
        return _ZERO_IMPACT
    impacts = []
    for signature in yes_signatures - no_signatures:
        impacts.append(min(
            _signature_diff(signature, other) for other in no_signatures
        ))
    for signature in no_signatures - yes_signatures:
        impacts.append(min(
            _signature_diff(signature, other) for other in yes_signatures
        ))
    return max(impacts) if impacts else _ZERO_IMPACT


def _possible_summary(signatures):
    return {
        'statuses': sorted({signature[0] for signature in signatures}),
        'primary': sorted({
            signature[1] for signature in signatures if signature[1] is not None
        }),
        'diagnoses': sorted({
            diagnosis for signature in signatures for diagnosis in signature[2]
        }),
        'findings': sorted({
            finding for signature in signatures for finding in signature[3]
        }),
        'specific_advice': sorted({
            advice
            for signature in signatures
            for _diagnosis, advice_items in signature[4]
            for advice in advice_items
        }),
        'candidate_strengths': {k: sorted({strength for signature in signatures for cid, strength in signature[6] if cid == k}) for k in sorted({cid for signature in signatures for cid, _ in signature[6]})},
        'primary_cf_percent': sorted({
            signature[5] for signature in signatures if signature[1] is not None and signature[5] is not None
        }),
    }


def _immediate_summary(core):
    return {
        'status': core['status'],
        'primary': core['diagnoses'][0]['id'] if core['status'] == 'diagnosed' else None,
        'top_candidate': core['diagnoses'][0]['id'] if core['diagnoses'] else None,
        'diagnoses': [diagnosis['id'] for diagnosis in core['diagnoses']],
        'findings': [finding['id'] for finding in core['findings']],
        'specific_advice': {
            diagnosis['id']: list(diagnosis['specific_advice'])
            for diagnosis in core['diagnoses'] if diagnosis['specific_advice']
        },
        'conflicts': core['conflicts'],
        'primary_cf_percent': (
            core['diagnoses'][0]['cf_percent'] if core['status'] == 'diagnosed' else None
        ),
        'diagnoses_cf_percent': {
            diagnosis['id']: diagnosis['cf_percent']
            for diagnosis in core['diagnoses']
        },
    }


def _candidate_impact(fact_id, answers, prepared, core, simulation):
    from itertools import combinations
    options = KNOWN_VALUES if prepared['prepared_facts'][fact_id]['ambiguous'] else ('Y', 'N')
    value_sets = simulation['signatures_by_variable'].get(fact_id, {})
    impact = _ZERO_IMPACT
    for left, right in combinations(options, 2):
        impact = max(impact, _set_impact(value_sets.get(left, set()), value_sets.get(right, set())))
    paired = {}
    for assignment, signature in simulation.get('completions', []):
        value = assignment.get(fact_id)
        if value not in options + (('U',) if answers.get(fact_id) == 'U' else ()):
            continue
        key = tuple(sorted((fact, val) for fact, val in assignment.items() if fact != fact_id))
        paired.setdefault(key, {})[value] = signature
    for values in paired.values():
        for left, right in combinations(values.values(), 2):
            impact = max(impact, _signature_diff(left, right))
    immediate = {v: _core({**answers, fact_id: v}, prepared) for v in options}
    valid = [v for v in options if immediate[v]['status'] != 'invalid']
    for left, right in combinations(valid, 2):
        impact = max(impact, _signature_diff(immediate[left]['signature'], immediate[right]['signature']))
    if len(valid) == 1:
        impact = max(impact, _signature_diff(immediate[valid[0]]['signature'], core['signature']))
    # A direct answer may advance evidence even when all complete scenarios are similar.
    for v in valid:
        impact = max(impact, _signature_diff(immediate[v]['signature'], core['signature']))
    branches = {v: {'immediate': _immediate_summary(immediate[v]),
                    'possible': _possible_summary(value_sets.get(v, set()))} for v in options}
    relevant = impact != _ZERO_IMPACT
    candidate_sets = [set(b['possible']['diagnoses']) for b in branches.values() if b['possible']['statuses']]
    finding_sets = [set(b['possible']['findings']) for b in branches.values() if b['possible']['statuses']]
    def distinguished(sets, current):
        if not relevant or not sets: return []
        if len(sets) == 1: return sorted(sets[0] - set(current))
        return sorted(set.union(*sets) - set.intersection(*sets))
    return {
        'fact': fact_id, 'impact': list(impact),
        'impact_components': ['primary', 'ranking_and_strength', 'specific_advice', 'findings', 'status', 'cf'],
        'relevant': relevant,
        'candidates_distinguished': distinguished(candidate_sets, [d['id'] for d in core['diagnoses']]),
        'findings_distinguished': distinguished(finding_sets, [f['id'] for f in core['findings']]),
        'if_yes': branches['Y'], 'if_no': branches['N'], 'branches': branches,
    }


def _cannot_check_analysis(answers, prepared, core):
    """Relevansi bersama fakta U, C, dan A.

    Menilai satu fakta pada satu waktu melewatkan bukti yang hanya
    menentukan bila beberapa fakta dilengkapi bersama. Analisis ini
    melepas seluruh fakta belum tahu sekaligus, lalu menilai dampak tiap
    fakta pada simulasi bersama itu. Nilai U, C, dan A tidak diubah
    menjadi Tidak pada hasil utama.
    """
    unknown = sorted(
        fact for fact, value in answers.items() if value in UNKNOWN_VALUES
    )
    if not unknown:
        return [], set(), [], []
    hypothetical_answers = {
        fact: value for fact, value in answers.items()
        if value not in UNKNOWN_VALUES
    }
    simulation = _simulate(hypothetical_answers, prepared)
    hypothetical_core = _core(hypothetical_answers, prepared)
    relevant = []
    for fact_id in unknown:
        info = _candidate_impact(
            fact_id, hypothetical_answers, prepared, hypothetical_core, simulation
        )
        if info['relevant']:
            relevant.append(fact_id)
    cannot = [f for f in relevant if answers[f] == 'C']
    not_applicable = [f for f in relevant if answers[f] == 'A']
    deferred = [f for f in relevant if answers[f] == 'U']
    return cannot, set(simulation['signatures']), not_applicable, deferred

def _rule_audit(answers, prepared, core, simulation):
    fired_ids = {rule['id'] for rule in core['fired_rules']}
    possible_ids = simulation['fired_possible'] if simulation else set()
    memory = core['memory']
    diagnoses_by_id = {diagnosis['id']: diagnosis for diagnosis in core['diagnoses']}
    findings_by_id = {finding['id']: finding for finding in core['findings']}
    pending = []
    blocked = []
    damped = []

    ordered_rules = sorted(
        prepared['rules'], key=lambda rule: (-rule['specificity'], rule['id'])
    )
    for rule in ordered_rules:
        satisfied = []
        missing = []
        for fact, value in rule['premises']:
            premise = {'fact': fact, 'value': value}
            if (fact, value) in memory:
                satisfied.append(premise)
            else:
                if fact in prepared['fact_ids']:
                    current = answers.get(fact, 'unanswered')
                else:
                    current = 'derived' if (fact, 'Y') in memory else 'not_derived'
                missing.append({**premise, 'current': current})
        detail = {
            'id': rule['id'],
            'conclusion': rule['conclusion'],
            'premises': [
                {'fact': fact, 'value': value} for fact, value in rule['premises']
            ],
            'satisfied_premises': satisfied,
            'missing_premises': missing,
            'missing_facts': sorted({
                premise['fact'] for premise in missing
                if premise['fact'] in prepared['fact_ids']
            }),
            'sources': list(rule['sources']),
            'cf': rule['cf'],
            'cf_reason': rule['cf_reason'],
            'reason': rule['reason'],
            'advice': rule['advice'],
        }
        if rule['id'] in fired_ids:
            # Aturan yang menyala tetapi kalah spesifik dari aturan lain
            # untuk kesimpulan yang sama dicatat sebagai teredam. Aturan
            # itu tetap ada di trace dan proof HOW.
            conclusion = diagnoses_by_id.get(rule['conclusion'])
            if conclusion is not None:
                more_specific = [
                    other for other in core['fired_rules']
                    if other['conclusion'] == rule['conclusion']
                    and other['specificity'] > rule['specificity']
                ]
                advice_already_present = (
                    not rule['advice']
                    or rule['advice'] in conclusion.get('specific_advice', [])
                )
                if more_specific and advice_already_present:
                    detail['damped_reason'] = (
                        'Aturan ini menyala, tetapi kesimpulan yang sama juga '
                        'diturunkan oleh aturan yang lebih spesifik; kontribusi CF aturan ini tetap dihitung. Aturan lain: '
                        + ', '.join(other['id'] for other in more_specific)
                        + '.'
                    )
                    damped.append(detail)
            continue
        if rule['id'] in possible_ids:
            conclusion = diagnoses_by_id.get(rule['conclusion']) or findings_by_id.get(
                rule['conclusion']
            )
            advice_already_present = (
                not rule['advice']
                or rule['advice'] in (conclusion or {}).get('specific_advice', [])
            )
            support_subset = set(rule['premise_facts']) <= set(
                (conclusion or {}).get('support_facts', [])
            )
            specificity_not_higher = (
                conclusion is not None
                and rule['specificity'] <= conclusion.get('_max_specificity', 0)
            ) if rule['conclusion'] in diagnoses_by_id else conclusion is not None
            if (
                conclusion is not None
                and advice_already_present
                and support_subset
                and specificity_not_higher
            ):
                detail['damped_reason'] = (
                    'Kesimpulan aturan ini sudah diturunkan oleh bukti yang '
                    'setidaknya sama spesifik, dan aturan ini tidak menambah '
                    'saran spesifik baru.'
                )
                damped.append(detail)
            else:
                pending.append(detail)
        else:
            reasons = []
            for premise in missing:
                fact = premise['fact']
                value = premise['value']
                current = premise['current']
                if fact in prepared['fact_ids']:
                    if _base_value(current) in ('Y', 'N'):
                        reasons.append(
                            f'{fact} dijawab {current}, bertentangan dengan premis {value}.'
                        )
                    elif current == 'C':
                        reasons.append(f'{fact} tidak bisa dicek.')
                    elif current == 'A':
                        reasons.append(f'{fact} tidak berlaku.')
                    else:
                        reasons.append(
                            f'{fact} belum dapat memenuhi premis {value} karena '
                            'prasyarat atau constraint pada skenario yang sah.'
                        )
                else:
                    reasons.append(
                        f'Temuan {fact} tidak dapat diturunkan dari jawaban saat ini.'
                    )
            detail['blocked_reasons'] = reasons
            blocked.append(detail)
    return pending, blocked, damped


def _rank_and_strength(core, simulation, cannot_check_relevant, hypothetical_signatures):
    diagnoses = core['diagnoses']
    if not diagnoses:
        return
    signatures = set(simulation['signatures']) if simulation else set()
    if not signatures:
        signatures = {core['signature']}
    all_signatures = signatures | hypothetical_signatures
    primary_id = diagnoses[0]['id']
    primary_stable = bool(simulation and simulation['signatures']) and all(signature[1] == primary_id for signature in all_signatures)
    possible_primary = {
        signature[1] for signature in all_signatures if signature[1] is not None
    }
    primary = diagnoses[0]
    for diagnosis in diagnoses:
        direct_rules = ', '.join(diagnosis['_direct_rule_ids'])
        base_reason = (
            f"Peringkat {diagnosis['rank']} dengan CF {diagnosis['cf_percent']} persen: "
            f"aturan langsung {direct_rules}, aturan langsung terkuat memakai "
            f"{diagnosis['_max_specificity']} premis, dan "
            f"{len(diagnosis['support_facts'])} fakta pendukung."
        )
        if diagnosis['rank'] == 1:
            if any(d['tied_with_leading'] for d in diagnoses):
                comparison = ' CF tertinggi setara dengan kandidat lain; urutan adalah pemecah seri.'
            elif len(diagnoses) == 1:
                comparison = ' Ini satu-satunya kandidat yang melewati ambang tampil saat ini.'
            else:
                comparison = (
                    f" CF ini tertinggi di antara {len(diagnoses)} kandidat "
                    'yang melewati ambang tampil.'
                )
            diagnosis['rank_reason'] = base_reason + comparison
            if primary_stable and diagnosis['is_primary']:
                stability = (
                    ' Peringkat teratas tetap pada skenario yang dimodelkan.'
                )
            elif any(sig[1] != core['signature'][1] for sig in all_signatures):
                stability = ' Skenario jawaban lain masih dapat mengubah diagnosis utama atau statusnya.'
            elif core['status'] != 'diagnosed':
                stability = ' Kandidat tertinggi belum memenuhi ambang diagnosis utama.'
            else:
                stability = ' Stabilitas belum dapat dipastikan dari skenario yang dimodelkan.'
            diagnosis['strength_reason'] += stability
        else:
            gap = primary['cf_percent'] - diagnosis['cf_percent']
            comparison = (
                f" Berada {gap} poin persen di bawah {primary_id} "
                f"({primary['cf_percent']} persen)."
            )
            if diagnosis['tied_with_leading']:
                comparison = ' CF setara dengan kandidat teratas; urutan ditentukan oleh pemecah seri, bukan bukti lebih kuat.'
            diagnosis['rank_reason'] = base_reason + comparison
            if diagnosis['id'] in possible_primary:
                diagnosis['strength_reason'] += (
                    ' Kandidat ini masih dapat menjadi diagnosis utama pada '
                    'skenario jawaban lain.'
                )


def _unknown_types(answers, prepared):
    return {
        value: sorted(
            fact for fact, answer in answers.items() if answer == value
        )
        for value in UNKNOWN_VALUES
    } | {
        'unanswered': sorted(
            fact for fact in prepared['fact_ids'] if fact not in answers
        )
    }


def _stop_reason(core, missing, next_candidates, cannot_check_relevant, not_applicable_relevant=()):
    if next_candidates:
        return None
    if core['status'] == 'invalid':
        return (
            'Jawaban bertentangan dengan constraint prasyarat. Perbaiki jawaban '
            'yang bertentangan sebelum diagnosis dilanjutkan.'
        )
    reasons = []
    if missing:
        reasons.append(
            'Fakta relevan masih belum dicek: ' + ', '.join(missing) + '.'
        )
    if cannot_check_relevant:
        reasons.append(
            'Fakta relevan tidak bisa dicek: '
            + ', '.join(cannot_check_relevant)
            + ', sehingga pembeda itu tidak dapat dipastikan dari jawaban saat ini.'
        )
    if not_applicable_relevant:
        reasons.append(
            'Pemeriksaan berhenti karena fakta relevan dinyatakan tidak '
            'berlaku: ' + ', '.join(not_applicable_relevant)
            + '. Ubah jawaban itu bila pilihan tidak berlaku keliru.'
        )
    if reasons:
        return ' '.join(reasons)
    if core['diagnoses']:
        primary = core['diagnoses'][0]['id']
        cf = core['diagnoses'][0]['cf_percent']
        return (
            f'Kandidat teratas {primary} (CF {cf} persen). Tidak ada pertanyaan baru yang memenuhi kriteria dampak; detail alternatif masih mungkin berubah.'
        )
    if core['findings']:
        return (
            'Tidak ada pertanyaan tersisa yang dapat mengubah status, temuan, '
            'atau saran spesifik berdasarkan jawaban saat ini.'
        )
    return (
        'Tidak ada pertanyaan tersisa yang dapat mengubah status, diagnosis '
        'utama, peringkat, temuan, atau saran spesifik berdasarkan jawaban saat ini.'
    )


def _cf_method():
    return {
        'uncertain_cf': UNCERTAIN_CF,
        'display_threshold_percent': round(CF_DISPLAY_THRESHOLD * 100),
        'diagnosis_threshold_percent': round(CF_DIAGNOSIS_THRESHOLD * 100),
        'strong_threshold_percent': round(CF_STRONG_THRESHOLD * 100),
        'formula': 'CF aturan terpicu = CF premis terlemah x CF aturan; gabungan searah = CF1 + CF2 x (1 - CF1).',
        'note': 'CF heuristik, bukan peluang statistik. Jalur bukti dapat saling bergantung; fakta yang tidak memenuhi jalur lain tidak mengurangi CF.',
    }


def _analyze(answers, kb):
    prepared = _prepare(kb)
    _validate_answers(answers, prepared)
    core = _core(answers, prepared)
    unknown_types = _unknown_types(answers, prepared)
    known = sum(1 for value in answers.values() if value in KNOWN_VALUES)
    unknown = sorted(
        fact for fact, value in answers.items() if value in UNKNOWN_VALUES
    )

    if core['status'] == 'invalid':
        stop_reason = _stop_reason(core, [], [], [])
        audit = {
            'kb_version': prepared['kb_version'],
            'kb_hash': prepared['kb_hash'],
            'pending_rules': [],
            'blocked_rules': [],
            'damped_rules': [],
            'pending_rule_ids': [],
            'blocked_rule_ids': [],
            'damped_rule_ids': [],
            'stop_reason': stop_reason,
            'unknown_types': unknown_types,
            'unknown_type_labels': dict(UNKNOWN_LABELS),
            'implied_facts': {},
            'candidate_impacts': [],
            'completion_count': 0,
            'possible_primary': [],
            'possible_diagnoses': [],
            'possible_statuses': ['invalid'],
            'cf_method': _cf_method(),
            'below_threshold_diagnoses': [],
        }
        result = {
            'status': 'invalid',
            'conflicts': core['conflicts'],
            'diagnoses': [],
            'primary': None,
            'top_candidate': None,
            'alternatives': [],
            'findings': [],
            'trace': [],
            'missing': [],
            'known': known,
            'unknown': unknown,
            'unknown_types': unknown_types,
            'unknown_type_labels': dict(UNKNOWN_LABELS),
            'kb_version': prepared['kb_version'],
            'kb_hash': prepared['kb_hash'],
            'pending_rules': [],
            'blocked_rules': [],
            'damped_rules': [],
            'stop_reason': stop_reason,
            'cf_method': _cf_method(),
            'audit': audit,
        }
        return {
            'prepared': prepared,
            'core': core,
            'simulation': None,
            'impacts': {},
            'missing': [],
            'next_candidates': [],
            'result': result,
        }

    simulation = _simulate(answers, prepared)
    implied_facts = simulation['implied_facts']
    eligible_pending = [
        fact_id for fact_id in prepared['variable_order']
        if answers.get(fact_id) not in KNOWN_VALUES + ('C', 'A')
        and _is_eligible(fact_id, answers, prepared, implied_facts)
    ]
    impacts = {
        fact_id: _candidate_impact(fact_id, answers, prepared, core, simulation)
        for fact_id in eligible_pending
    }
    # Fakta belum dijawab yang nilainya sudah terpaksa oleh jawaban lain
    # tidak ditanyakan dan tidak dicatat sebagai bukti yang kurang.
    missing = sorted(
        fact_id for fact_id, info in impacts.items() if info['relevant']
    )
    next_candidates = [
        fact_id for fact_id in eligible_pending
        if fact_id not in answers
        and fact_id not in implied_facts
        and impacts[fact_id]['relevant']
    ]
    missing = [
        fact_id for fact_id in missing
        if not (
            fact_id not in answers
            and fact_id in implied_facts
            and fact_id not in next_candidates
        )
    ]
    cannot_check_relevant = []
    not_applicable_relevant = []
    deferred_relevant = []
    hypothetical_signatures = set()
    if any(value in UNKNOWN_VALUES for value in answers.values()):
        (
            cannot_check_relevant, hypothetical_signatures,
            not_applicable_relevant, deferred_relevant,
        ) = _cannot_check_analysis(answers, prepared, core)
    # Fakta U yang relevan secara bersama tetap dicatat sebagai bukti
    # yang masih diperlukan, walaupun belum layak ditanyakan sekarang.
    missing = sorted(set(missing) | set(deferred_relevant))

    _rank_and_strength(
        core, simulation, cannot_check_relevant, hypothetical_signatures
    )
    pending_rules, blocked_rules, damped_rules = _rule_audit(
        answers, prepared, core, simulation
    )
    stop_reason = _stop_reason(
        core, missing, next_candidates, cannot_check_relevant,
        not_applicable_relevant,
    )

    diagnoses = []
    for diagnosis in core['diagnoses']:
        public_diagnosis = {
            key: value for key, value in diagnosis.items()
            if not key.startswith('_')
        }
        diagnoses.append(public_diagnosis)

    candidate_impacts = sorted(
        impacts.values(),
        key=lambda info: (tuple(-item for item in info['impact']), info['fact']),
    )
    possible = _possible_summary(simulation['signatures'])
    audit = {
        'kb_version': prepared['kb_version'],
        'kb_hash': prepared['kb_hash'],
        'pending_rules': pending_rules,
        'blocked_rules': blocked_rules,
        'damped_rules': damped_rules,
        'pending_rule_ids': [rule['id'] for rule in pending_rules],
        'blocked_rule_ids': [rule['id'] for rule in blocked_rules],
        'damped_rule_ids': [rule['id'] for rule in damped_rules],
        'stop_reason': stop_reason,
        'unknown_types': unknown_types,
        'unknown_type_labels': dict(UNKNOWN_LABELS),
        'implied_facts': implied_facts,
        'candidate_impacts': candidate_impacts,
        'completion_count': simulation['completion_count'],
        'possible_primary': possible['primary'],
        'possible_diagnoses': possible['diagnoses'],
        'possible_statuses': possible['statuses'],
        'simulation_scope': 'Y/N, YR/NR untuk fakta ambigu, U sebagai penundaan; C/A yang sudah dijawab tetap. Bukan estimasi peluang.',
        'cannot_check_relevant': cannot_check_relevant,
        'not_applicable_relevant': not_applicable_relevant,
        'forced_if_answered': implied_facts,
        'cf_method': _cf_method(),
        'below_threshold_diagnoses': core.get('below_threshold', []),
        'ranked_cf_percent': {
            diagnosis['id']: diagnosis['cf_percent'] for diagnosis in diagnoses
        },
        'evidence_dependency_note': 'Kontribusi searah dapat berbagi premis; bobot bukan kalibrasi empiris. Aturan teredam yang terpicu tetap menyumbang CF.',
    }
    result = {
        'status': core['status'],
        'conflicts': [],
        'diagnoses': diagnoses,
        'primary': diagnoses[0] if core['status'] == 'diagnosed' else None,
        'top_candidate': diagnoses[0] if diagnoses else None,
        'alternatives': diagnoses[1:],
        'findings': core['findings'],
        'trace': core['trace'],
        'missing': missing,
        'missing_details': (
            [{'id': f, 'type': answers.get(f, 'U')} for f in missing]
            + [{'id': f, 'type': 'C'} for f in cannot_check_relevant if f not in missing]
            + [{'id': f, 'type': 'A'} for f in not_applicable_relevant if f not in missing]
        ),
        'known': known,
        'unknown': unknown,
        'unknown_types': unknown_types,
        'unknown_type_labels': dict(UNKNOWN_LABELS),
        'kb_version': prepared['kb_version'],
        'kb_hash': prepared['kb_hash'],
        'pending_rules': pending_rules,
        'blocked_rules': blocked_rules,
        'damped_rules': damped_rules,
        'stop_reason': stop_reason,
        'cf_method': _cf_method(),
        'below_threshold_diagnoses': core.get('below_threshold', []),
        'audit': audit,
    }
    return {
        'prepared': prepared,
        'core': core,
        'simulation': simulation,
        'impacts': impacts,
        'missing': missing,
        'next_candidates': next_candidates,
        'result': result,
    }


def infer(answers, kb):
    """Jalankan forward chaining dan audit hasil.

    Kunci lama status, conflicts, diagnoses, findings, trace, missing,
    known, dan unknown dipertahankan. Diagnosis kini terurut peringkat
    dan dilengkapi role, strength, rank_reason, serta support_facts.
    """
    return _analyze(answers, kb)['result']


def _why_dynamic(fact_id, analysis):
    prepared = analysis['prepared']
    if fact_id is None:
        return {
            'fact': None,
            'fact_name': None,
            'candidates_distinguished': [],
            'findings_distinguished': [],
            'if_yes': None,
            'if_no': None,
            'text': analysis['result']['stop_reason'],
        }

    info = analysis['impacts'][fact_id]
    fact_name = prepared['fact_by_id'][fact_id].get('name', fact_id)
    distinguished = info['candidates_distinguished']
    if distinguished:
        opening = (
            f"Pertanyaan {fact_id} membedakan kandidat "
            f"{', '.join(distinguished)}."
        )
    elif info['findings_distinguished']:
        opening = (
            f"Pertanyaan {fact_id} membedakan temuan "
            f"{', '.join(info['findings_distinguished'])}."
        )
    else:
        opening = (
            f'Pertanyaan {fact_id} dapat mengubah status, peringkat, atau '
            'saran spesifik.'
        )

    def describe(label, branch):
        immediate = branch['immediate']
        if immediate['status'] == 'invalid':
            return (
                f'Jika {label}, jawaban bertentangan dengan constraint '
                'prasyarat dan perlu diperbaiki.'
            )
        primary = immediate['primary'] or 'belum ada'
        possible_primary = ', '.join(branch['possible']['primary']) or 'belum ada'
        possible_diagnoses = ', '.join(branch['possible']['diagnoses']) or 'belum ada'
        cf = immediate.get('primary_cf_percent')
        cf_text = f' dengan CF {cf} persen' if cf is not None else ''
        current = ', '.join(f'{k} {v}%' for k,v in immediate['diagnoses_cf_percent'].items()) or 'belum ada'
        strengths = '; '.join(f'{k}: {", ".join(v)}' for k,v in branch['possible']['candidate_strengths'].items()) or 'belum ada'
        return (
            f"Jika {label}, hasil langsung berstatus {immediate['status']} "
            f'dengan diagnosis utama {primary}{cf_text}. Pada skenario lanjutan, '
            f'diagnosis utama yang mungkin adalah {possible_primary}, dan '
            f'diagnosis yang mungkin muncul adalah {possible_diagnoses}. '
            f'Kandidat langsung: {current}. Kelas bukti skenario: {strengths}.'
        )

    text = ' '.join([
        opening,
        describe('Ya', info['if_yes']),
        describe('Tidak', info['if_no']),
        *[describe(label, info['branches'][v]) for v, label in [('YR', 'Sepertinya ya'), ('NR', 'Sepertinya tidak')] if v in info['branches']],
    ])
    return {
        'fact': fact_id,
        'fact_name': fact_name,
        'candidates_distinguished': distinguished,
        'findings_distinguished': info['findings_distinguished'],
        'impact': info['impact'],
        'if_yes': info['if_yes'],
        'if_no': info['if_no'],
        'branches': info['branches'],
        'text': text,
    }


def next_question_info(answers, flow, kb, *, _analysis=None):
    """Pilih pertanyaan berikutnya dari simulasi skenario terdefinisi (termasuk ragu dan penundaan).

    Hanya fakta belum dijawab dan layak ditanyakan yang menjadi kandidat.
    Kandidat harus dapat mengubah status, diagnosis utama, peringkat,
    temuan, atau saran spesifik, baik langsung maupun pada skenario
    lanjutan. Dampak terbesar dipilih lebih dulu, lalu urutan alur.
    Fakta U tidak ditanyakan ulang dalam konsultasi yang sama, sedangkan
    fakta C dan A tidak ditanyakan lagi.
    """
    prepared = _prepare(kb)
    if flow not in prepared['flows']:
        raise ValueError('Alur tidak valid.')
    analysis = _analysis if _analysis is not None else _analyze(answers, kb)
    flow_order = prepared['flows'][flow].get('order') or []
    flow_index = {fact_id: index for index, fact_id in enumerate(flow_order)}
    candidates = sorted(
        analysis['next_candidates'],
        key=lambda fact_id: (
            tuple(-item for item in analysis['impacts'][fact_id]['impact']),
            flow_index.get(fact_id, len(flow_order)),
            fact_id,
        ),
    )
    next_fact = candidates[0] if candidates else None
    candidate_impacts = [
        analysis['impacts'][fact_id] for fact_id in candidates
    ]
    # Sertakan juga kandidat layak yang tidak relevan agar audit pemilihan
    # pertanyaan dapat diperiksa, sesudah kandidat relevan.
    irrelevant = [
        info for fact_id, info in analysis['impacts'].items()
        if fact_id not in answers and fact_id not in candidates
    ]
    irrelevant.sort(key=lambda info: (
        tuple(-item for item in info['impact']),
        flow_index.get(info['fact'], len(flow_order)),
        info['fact'],
    ))
    candidate_impacts.extend(irrelevant)

    return {
        'next': next_fact,
        'why_dynamic': _why_dynamic(next_fact, analysis),
        'stop_reason': None if next_fact else analysis['result']['stop_reason'],
        'candidate_impacts': candidate_impacts,
        'missing': analysis['missing'],
        'status': analysis['result']['status'],
        'primary': (
            analysis['result']['primary']['id']
            if analysis['result']['primary'] else None
        ),
        'primary_cf_percent': (
            analysis['result']['primary']['cf_percent']
            if analysis['result']['primary'] else None
        ),
        'ranked_cf_percent': {
            diagnosis['id']: diagnosis['cf_percent']
            for diagnosis in analysis['result']['diagnoses']
        },
    }


def next_question(answers, flow, kb):
    """Kompatibilitas lama: kembalikan kode fakta berikutnya atau None."""
    return next_question_info(answers, flow, kb)['next']


def evaluate(answers, flow, kb):
    """Respons web atomik dari satu analisis, untuk API lokal dan Vercel."""
    if not isinstance(flow, str) or flow not in kb['flows']:
        raise ValueError('Alur tidak valid.')
    analysis = _analyze(answers, kb)
    info = next_question_info(answers, flow, kb, _analysis=analysis)
    return {**analysis['result'], **{k: info.get(k) for k in ('next', 'why_dynamic', 'stop_reason')}}
