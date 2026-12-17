"""Generic deterministic production-rule engine.

Nilai jawaban:
Y = Ya yakin, N = Tidak yakin, YR = Ya tapi ragu, NR = Tidak tapi ragu,
U = belum dicek, C = tidak bisa dicek, A = tidak berlaku.
YR dan NR hanya sah untuk fakta ambigu. Nilai U, C, dan A tidak pernah
dianggap Tidak. CF fakta yakin 1,0, ragu 0,7, belum tahu 0.

Engine ini tidak memuat aturan diagnosis khusus Wi-Fi. Peringkat,
fakta kurang yang relevan, dan pertanyaan berikutnya dihitung dari
simulasi skenario jawaban atas basis pengetahuan yang diberikan.
"""
from pathlib import Path
import hashlib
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
    cached = _PREPARED_CACHE.get(cache_key)
    if cached is not None and cached['kb'] is kb:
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

    kb_hash = _kb_hash(kb)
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

    for constraint in kb.get('constraints') or []:
        if not constraint.get('premises') or any(
            premise['fact'] not in facts or premise['value'] not in ('Y', 'N')
            for premise in constraint['premises']
        ):
            raise ValueError('Invalid constraint')

    for fact in kb.get('facts') or []:
        if 'ambiguous' in fact and not isinstance(fact['ambiguous'], bool):
            raise ValueError('Invalid ambiguous flag')
        for clause in fact.get('when') or []:
            for condition in clause:
                dependency, values = condition.split(':', 1)
                if (
                    dependency not in facts
                    or dependency == fact['id']
                    or not set(values.split('|')) <= set(ANSWER_VALUES)
                ):
                    raise ValueError('Invalid navigation condition')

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
                premise_cfs.append({'fact': fact, 'value': value, 'cf': round(cf, 4)})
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
            'strength': _cf_label(cf),
            'strength_reason': (
                f"CF {round(cf * 100)} persen masuk label {_cf_label(cf)} "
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
        diagnosis['role'] = 'primary' if index == 1 else 'alternative'
        diagnosis['is_primary'] = index == 1
    return diagnoses, findings, below_threshold


def _signature(status, diagnoses, findings):
    return (
        status,
        diagnoses[0]['id'] if diagnoses else None,
        # Relevansi pertanyaan dinilai dari diagnosis utama dan saran
        # spesifiknya. Kandidat alternatif tambahan yang tidak dapat
        # mengalahkan diagnosis utama tidak memaksa pertanyaan lanjutan.
        (diagnoses[0]['id'],) if diagnoses else (),
        tuple(finding['id'] for finding in findings) if not diagnoses else (),
        ((diagnoses[0]['id'], tuple(sorted(diagnoses[0]['specific_advice']))),)
        if diagnoses else (),
        diagnoses[0]['cf_percent'] if diagnoses else None,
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
            'signature': ('invalid', None, (), (), (), None),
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
    """Enumerasi skenario jawaban Y atau N untuk fakta yang masih pending.

    Fakta pending adalah fakta belum dijawab atau bernilai U. Dalam satu
    skenario, fakta yang menjadi layak ditanyakan dijawab Y atau N,
    sedangkan fakta yang tidak layak tetap tidak berlaku dalam skenario
    itu. Skenario yang melanggar constraint prasyarat dibuang. Nilai C
    dan A tetap tetap, sehingga tidak disimulasikan sebagai Ya atau Tidak.
    """
    cache_key = (id(prepared['kb']), tuple(sorted(answers.items())))
    cached = _SIMULATION_CACHE.get(cache_key)
    if cached is not None and cached['kb'] is prepared['kb']:
        return cached['summary']
    if len(_SIMULATION_CACHE) >= 512:
        _SIMULATION_CACHE.clear()

    variables = [
        fact_id for fact_id in prepared['variable_order']
        if answers.get(fact_id) not in KNOWN_VALUES + ('C', 'A')
    ]
    variable_set = set(variables)
    fixed = {
        fact: value for fact, value in answers.items()
        if value in KNOWN_VALUES + UNKNOWN_VALUES
    }
    assignment = {}
    signatures = set()
    signatures_by_variable = {
        fact_id: {'Y': set(), 'N': set()} for fact_id in variables
    }
    fired_possible = set()
    completion_count = 0
    completions = []

    def known_value(fact_id):
        if fact_id in fixed:
            return _base_value(fixed[fact_id])
        if fact_id in assignment:
            return 'U' if assignment[fact_id] == 'X' else assignment[fact_id]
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
            fact: value for fact, value in assignment.items() if value in ('Y', 'N')
        })
        return any(
            all(values.get(fact) == value for fact, value in constraint['premises'])
            for constraint in prepared['constraints']
        )

    def record_completion():
        nonlocal completion_count
        for fact_id, value in assignment.items():
            state = eligibility_state(fact_id)
            if value in ('Y', 'N') and state is not True:
                return
            if value == 'X' and state is True:
                return
        memory = {
            (fact, _base_value(value))
            for fact, value in fixed.items() if value in KNOWN_VALUES
        }
        memory.update(
            (fact, value) for fact, value in assignment.items() if value in ('Y', 'N')
        )
        memory, fired = _closure(memory, prepared)
        scenario_answers = dict(fixed)
        scenario_answers.update({
            fact: value for fact, value in assignment.items() if value in ('Y', 'N')
        })
        diagnoses, findings, _below = _diagnoses_and_findings(
            memory, fired, prepared, scenario_answers
        )
        status = (
            'diagnosed'
            if diagnoses and diagnoses[0]['cf'] >= CF_DIAGNOSIS_THRESHOLD
            else 'partial' if diagnoses or findings else 'undetermined'
        )
        signature = _signature(status, diagnoses, findings)
        completion_count += 1
        signatures.add(signature)
        completions.append((dict(assignment), signature))
        fired_possible.update(rule['id'] for rule in fired)
        for fact_id, value in assignment.items():
            if value in ('Y', 'N'):
                signatures_by_variable[fact_id][value].add(signature)

    def recurse(index):
        if index == len(variables):
            record_completion()
            return
        fact_id = variables[index]
        state = eligibility_state(fact_id)
        if state is True:
            options = ('Y', 'N')
        elif state is False:
            options = ('X',)
        else:
            options = ('Y', 'N', 'X')
        for value in options:
            assignment[fact_id] = value
            if not has_conflict():
                recurse(index + 1)
            del assignment[fact_id]

    recurse(0)

    implied_facts = {}
    for fact_id, value_sets in signatures_by_variable.items():
        if value_sets['Y'] and not value_sets['N']:
            implied_facts[fact_id] = 'Y'
        elif value_sets['N'] and not value_sets['Y']:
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


def _signature_diff(first, second):
    ranking_diff = len(set(first[2]) ^ set(second[2]))
    if set(first[2]) == set(second[2]) and first[2] != second[2]:
        ranking_diff += 1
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
    if first[1] is not None and first[1] == second[1]:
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
        'primary_cf_percent': sorted({
            signature[5] for signature in signatures if signature[5] is not None
        }),
    }


def _immediate_summary(core):
    return {
        'status': core['status'],
        'primary': core['diagnoses'][0]['id'] if core['diagnoses'] else None,
        'diagnoses': [diagnosis['id'] for diagnosis in core['diagnoses']],
        'findings': [finding['id'] for finding in core['findings']],
        'specific_advice': {
            diagnosis['id']: list(diagnosis['specific_advice'])
            for diagnosis in core['diagnoses'] if diagnosis['specific_advice']
        },
        'conflicts': core['conflicts'],
        'primary_cf_percent': (
            core['diagnoses'][0]['cf_percent'] if core['diagnoses'] else None
        ),
        'diagnoses_cf_percent': {
            diagnosis['id']: diagnosis['cf_percent']
            for diagnosis in core['diagnoses']
        },
    }


def _candidate_impact(fact_id, answers, prepared, core, simulation):
    value_sets = simulation['signatures_by_variable'].get(
        fact_id, {'Y': set(), 'N': set()}
    )
    impact = _set_impact(value_sets['Y'], value_sets['N'])
    paired = {}
    for assignment, signature in simulation.get('completions', []):
        value = assignment.get(fact_id)
        if value not in ('Y', 'N'):
            continue
        key = tuple(sorted(
            (fact, val) for fact, val in assignment.items() if fact != fact_id
        ))
        paired.setdefault(key, {})[value] = signature
    for values in paired.values():
        if 'Y' in values and 'N' in values:
            impact = max(impact, _signature_diff(values['Y'], values['N']))
    immediate_cores = {
        value: _core({**answers, fact_id: value}, prepared)
        for value in ('Y', 'N')
    }
    valid_values = [
        value for value in ('Y', 'N')
        if immediate_cores[value]['status'] != 'invalid'
    ]
    if len(valid_values) == 2:
        immediate_impact = _signature_diff(
            immediate_cores['Y']['signature'],
            immediate_cores['N']['signature'],
        )
    elif len(valid_values) == 1:
        valid_signature = immediate_cores[valid_values[0]]['signature']
        immediate_impact = (
            _signature_diff(valid_signature, core['signature'])
            if valid_signature != core['signature'] else _ZERO_IMPACT
        )
    else:
        immediate_impact = _ZERO_IMPACT
    impact = max(impact, immediate_impact)

    yes_possible = _possible_summary(value_sets['Y'])
    no_possible = _possible_summary(value_sets['N'])
    relevant = impact != _ZERO_IMPACT
    if not relevant:
        candidates_distinguished = []
        findings_distinguished = []
    elif value_sets['Y'] and value_sets['N']:
        candidates_distinguished = sorted(
            set(yes_possible['diagnoses']) ^ set(no_possible['diagnoses'])
        )
        findings_distinguished = sorted(
            set(yes_possible['findings']) ^ set(no_possible['findings'])
        )
    else:
        # Satu nilai mustahil karena constraint. Kandidat yang dibedakan
        # adalah kandidat baru pada nilai yang sah dibandingkan hasil kini.
        possible = yes_possible if value_sets['Y'] else no_possible
        candidates_distinguished = sorted(
            set(possible['diagnoses'])
            - {diagnosis['id'] for diagnosis in core['diagnoses']}
        )
        findings_distinguished = sorted(
            set(possible['findings'])
            - {finding['id'] for finding in core['findings']}
        )
    return {
        'fact': fact_id,
        'impact': list(impact),
        'impact_components': [
            'primary', 'ranking', 'specific_advice', 'findings', 'status', 'cf'
        ],
        'relevant': relevant,
        'candidates_distinguished': candidates_distinguished,
        'findings_distinguished': findings_distinguished,
        'if_yes': {
            'immediate': _immediate_summary(immediate_cores['Y']),
            'possible': yes_possible,
        },
        'if_no': {
            'immediate': _immediate_summary(immediate_cores['N']),
            'possible': no_possible,
        },
    }


def _cannot_check_analysis(answers, prepared, core):
    relevant = []
    hypothetical_signatures = set()
    for fact_id in sorted(fact for fact, value in answers.items() if value == 'C'):
        hypothetical_answers = {
            fact: value for fact, value in answers.items() if fact != fact_id
        }
        simulation = _simulate(hypothetical_answers, prepared)
        hypothetical_signatures.update(simulation['signatures'])
        impact_info = _candidate_impact(
            fact_id, hypothetical_answers, prepared, core, simulation
        )
        if impact_info['relevant']:
            relevant.append(fact_id)
    return relevant, hypothetical_signatures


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
                        'diturunkan oleh aturan yang lebih spesifik: '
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
    primary_stable = all(signature[1] == primary_id for signature in all_signatures)
    possible_primary = {
        signature[1] for signature in all_signatures if signature[1] is not None
    }
    primary = diagnoses[0]
    for diagnosis in diagnoses:
        direct_rules = ', '.join(diagnosis['_direct_rule_ids'])
        base_reason = (
            f"Peringkat {diagnosis['rank']} dengan CF {diagnosis['cf_percent']} persen: "
            f"aturan langsung {direct_rules}, aturan paling spesifik "
            f"{diagnosis['_max_specificity']} premis, dan "
            f"{len(diagnosis['support_facts'])} fakta pendukung."
        )
        if diagnosis['role'] == 'primary':
            if len(diagnoses) == 1:
                comparison = ' Ini satu-satunya kandidat yang melewati ambang tampil saat ini.'
            else:
                comparison = (
                    f" CF ini tertinggi di antara {len(diagnoses)} kandidat "
                    'yang melewati ambang tampil.'
                )
            diagnosis['rank_reason'] = base_reason + comparison
            if primary_stable:
                stability = (
                    ' Diagnosis utama tetap pada semua skenario fakta yang '
                    'masih dapat ditanyakan.'
                )
            else:
                stability = (
                    ' Skenario jawaban lain masih dapat mengganti diagnosis utama.'
                )
            diagnosis['strength_reason'] += stability
        else:
            gap = primary['cf_percent'] - diagnosis['cf_percent']
            comparison = (
                f" Berada {gap} poin persen di bawah {primary_id} "
                f"({primary['cf_percent']} persen)."
            )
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


def _stop_reason(core, missing, next_candidates, cannot_check_relevant):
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
    if reasons:
        return ' '.join(reasons)
    if core['diagnoses']:
        primary = core['diagnoses'][0]['id']
        cf = core['diagnoses'][0]['cf_percent']
        return (
            f'Diagnosis utama {primary} dengan CF {cf} persen dan peringkatnya '
            'tidak berubah pada skenario jawaban fakta yang masih dapat ditanyakan.'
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
        'note': 'CF adalah keyakinan sistem pakar, bukan peluang statistik.',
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
    missing = sorted(
        fact_id for fact_id, info in impacts.items() if info['relevant']
    )
    next_candidates = [
        fact_id for fact_id in eligible_pending
        if fact_id not in answers and impacts[fact_id]['relevant']
    ]

    cannot_check_relevant = []
    hypothetical_signatures = set()
    if any(value == 'C' for value in answers.values()):
        cannot_check_relevant, hypothetical_signatures = _cannot_check_analysis(
            answers, prepared, core
        )

    _rank_and_strength(
        core, simulation, cannot_check_relevant, hypothetical_signatures
    )
    pending_rules, blocked_rules, damped_rules = _rule_audit(
        answers, prepared, core, simulation
    )
    stop_reason = _stop_reason(
        core, missing, next_candidates, cannot_check_relevant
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
        'cannot_check_relevant': cannot_check_relevant,
        'cf_method': _cf_method(),
        'below_threshold_diagnoses': core.get('below_threshold', []),
        'ranked_cf_percent': {
            diagnosis['id']: diagnosis['cf_percent'] for diagnosis in diagnoses
        },
    }
    result = {
        'status': core['status'],
        'conflicts': [],
        'diagnoses': diagnoses,
        'primary': diagnoses[0] if diagnoses else None,
        'alternatives': diagnoses[1:],
        'findings': core['findings'],
        'trace': core['trace'],
        'missing': missing,
        'missing_details': [{'id': f, 'type': answers.get(f, 'U')} for f in missing] + [{'id': f, 'type': 'C'} for f in cannot_check_relevant if f not in missing],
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
        return (
            f"Jika {label}, hasil langsung berstatus {immediate['status']} "
            f'dengan diagnosis utama {primary}{cf_text}. Pada skenario lanjutan, '
            f'diagnosis utama yang mungkin adalah {possible_primary}, dan '
            f'diagnosis yang mungkin muncul adalah {possible_diagnoses}.'
        )

    text = ' '.join([
        opening,
        describe('Ya', info['if_yes']),
        describe('Tidak', info['if_no']),
    ])
    return {
        'fact': fact_id,
        'fact_name': fact_name,
        'candidates_distinguished': distinguished,
        'findings_distinguished': info['findings_distinguished'],
        'impact': info['impact'],
        'if_yes': info['if_yes'],
        'if_no': info['if_no'],
        'text': text,
    }


def next_question_info(answers, flow, kb):
    """Pilih pertanyaan berikutnya dari simulasi skenario yang eksak.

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
    analysis = _analyze(answers, kb)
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
