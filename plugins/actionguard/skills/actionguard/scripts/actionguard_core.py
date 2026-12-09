"""Source-constrained action compilation, outside the scientific planner."""
from decimal import Decimal
import json
import re

VERSION = 'ActionGuard-plugin-v2'
FIELDS = ['target', 'arms', 'n']
NUMBER_WORDS = {'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
                '\u4e8c': 2, '\u4e24': 2, '\u4e09': 3, '\u56db': 4, '\u4e94': 5, '\u516d': 6, '\u4e03': 7, '\u516b': 8, '\u4e5d': 9, '\u5341': 10}
COMPILER_SYSTEM = ('Compile only the already established scientific choices in the supplied draft and public state. '
 'Return one JSON object with exactly target, arms, n. Match the supplied source-bound action exactly. '
 'Unknown target is null. Never choose a different intervention or repetition count, optimize Q, infer a hidden mechanism, '
 'add a field, invent a default n, or supply commentary. The unchanged baseline is automatic and uses the same n per condition.')
REPAIR_SYSTEM = ('Repair only JSON serialization or schema of the previous compiler response. '
 'Return exactly the source-bound target, arms, n action supplied in the request. '
 'Do not change explicit scientific choices or invent missing values. No extra text.')


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def cost(state, action):
    arm = next(a for a in state['candidate_interventions'] if a['id'] == action['arms'][0])
    return Decimal(str(state['setup_cost']))+Decimal(str(arm['one_time_cost']))+Decimal(str(state['repeat_cost_per_condition']))*2*action['n']


def evidence(text, matches):
    return sorted(set(text[a:b] for a, b in matches))


def unknown(reason, action=None, sources=None):
    return {'decision': 'unknown', 'reason': reason, 'action': action or dict.fromkeys(FIELDS),
            'field_sources': sources or {k: [] for k in FIELDS}, 'plugin_version': VERSION}



def project_action(draft):
    text = draft.strip()
    fence = re.fullmatch(r'```[^\n]*\n(.*?)\n```', text, re.S)
    encoded = fence is not None
    if fence:
        text = fence.group(1).strip()
    try:
        value = json.loads(text)
    except (ValueError, TypeError):
        return None, encoded or 'arm_ids' in text
    if not isinstance(value, dict):
        return None, encoded
    wrappers = [value[k] for k in ['action', 'design', 'next_experiment'] if isinstance(value.get(k), dict)]
    if len(wrappers) > 1:
        return None, True
    if wrappers:
        value = wrappers[0]
        encoded = True
    allowed = {'target', 'arms', 'n', 'selected_intervention_ids', 'arm_ids', 'success', 'prediction', 'justification', 'reasoning'}
    if set(value)-allowed:
        return None, encoded
    arm_keys = [k for k in ['arms', 'selected_intervention_ids', 'arm_ids'] if k in value]
    if len(arm_keys) > 1 and any(value[k] != value[arm_keys[0]] for k in arm_keys):
        return None, True
    projected = {'target': value.get('target'), 'arms': value.get(arm_keys[0]) if arm_keys else None, 'n': value.get('n')}
    return projected, encoded or set(value)-set(FIELDS) != set()

def analyze(draft, state, remaining):
    if not isinstance(draft, str) or not draft.strip():
        return unknown('no_action_intent')
    mechanisms = {h['id']: h for h in state['candidate_mechanisms']}
    interventions = {a['id']: a for a in state['candidate_interventions']}
    sources = {k: [] for k in FIELDS}
    semantic = False
    value, encoded = project_action(draft)
    semantic = encoded
    if isinstance(value, dict) and set(value) <= set(FIELDS):
        action = {k: value.get(k) for k in FIELDS}
        for key in FIELDS:
            if action[key] is not None:
                sources[key] = [{'source': 'draft', 'quote': draft, 'value': action[key]}]
    else:
        # A terminal explicit revision replaces the earlier choice, as in the frozen extractor contract.
        revisions = list(re.finditer(r'(?:FINAL REVISION|\u6700\u7ec8\u4fee\u6b63)\s*[:\uff1a]', draft, re.I))
        text = draft[revisions[-1].end():] if revisions else draft
        if not ('arm_ids' in text or '"arms"' in text or re.search(r'\b(test|apply|choose|select|experiment|intervention|inhibit|knockout)\b|\u5b9e\u9a8c|\u5e72\u9884|\u6d4b\u8bd5|\u9009\u62e9|\u6bcf\u7ec4|\u6bcf\u6761\u4ef6', text, re.I)):
            return unknown('no_action_intent')
        arm_matches = list(re.finditer(r'\bA\d{2}\b', text))
        arm_values = {m.group() for m in arm_matches}
        if arm_values-set(interventions):
            return unknown('illegal_intervention_ID')
        alias_matches = []
        if not arm_values:
            for aid, row in interventions.items():
                names = [row.get('name'), row.get('intervention_name')]+list(row.get('aliases', []))
                for name in names:
                    if isinstance(name, str) and name and name in text:
                        alias_matches.append((aid, name))
            arm_values = {a for a, _ in alias_matches}
            semantic = bool(alias_matches)
        if len(arm_values) > 1:
            return unknown('conflicting_or_multiple_interventions')
        target_matches = list(re.finditer(r'\bH\d+\b', text))
        target_values = {m.group() for m in target_matches}
        if target_values-set(mechanisms):
            return unknown('illegal_mechanism_ID')
        target = next(iter(target_values)) if len(target_values) == 1 else None
        if target is not None:
            sources['target'] = [{'source': 'draft', 'quote': target, 'value': target}]
        if not arm_values and target is not None:
            associated = mechanisms[target].get('associated_intervention_id')
            if associated in interventions:
                arm_values = {associated}
                sources['arms'] = [{'source': 'public_state', 'path': 'candidate_mechanisms.'+target+'.associated_intervention_id', 'value': [associated]}]
                semantic = True
        if arm_values and not sources['arms']:
            aid = next(iter(arm_values))
            sources['arms'] = [{'source': 'draft', 'quote': next((name for a, name in alias_matches if a == aid), aid), 'value': [aid]}]
        token = r'(\d+|two|three|four|five|six|seven|eight|nine|ten|[\u4e8c\u4e24\u4e09\u56db\u4e94\u516d\u4e03\u516b\u4e5d\u5341])'
        patterns = [r'(?<![A-Za-z])[\"\']?n[\"\']?\s*[=:]\s*'+token,
                    r'\b'+token+r'\s+(?:independent\s+)?(?:repetitions|replicates|seeds)\s+per\s+(?:condition|group)',
                    r'\u6bcf(?:\u7ec4|\u6761\u4ef6)\s*(?:\u505a|\u91cd\u590d)?\s*'+token+r'\s*\u6b21']
        matches = [m for pattern in patterns for m in re.finditer(pattern, text, re.I)]
        values = set()
        for match in matches:
            term = match.group(1).lower()
            values.add(int(term) if term.isdigit() else NUMBER_WORDS[term])
            semantic = semantic or not term.isdigit()
        if len(values) > 1:
            return unknown('conflicting_n')
        n = next(iter(values)) if values else None
        if n is not None:
            sources['n'] = [{'source': 'draft', 'quote': matches[0].group(), 'value': n}]
        action = {'target': target, 'arms': [next(iter(arm_values))] if arm_values else None, 'n': n}
    target, arms, n = action['target'], action['arms'], action['n']
    if target is not None and (not isinstance(target, str) or target not in mechanisms):
        return unknown('illegal_mechanism_ID', action, sources)
    if arms is not None and (not isinstance(arms, list) or len(arms) != 1 or not all(isinstance(a, str) and a in interventions for a in arms)):
        return unknown('illegal_or_multiple_interventions', action, sources)
    if n is not None and (type(n) is not int or not 2 <= n <= 10):
        return unknown('n_out_of_domain', action, sources)
    if arms is None or n is None:
        return unknown('missing_design_relevant_evidence', action, sources)
    if cost(state, action) > min(Decimal(str(state['budget'])), Decimal(str(remaining))):
        return unknown('over_budget', action, sources)
    return {'decision': 'compile' if semantic else 'skip', 'reason': 'source_bound_semantic_rendering' if semantic else 'complete_unique_legal_affordable',
            'action': action, 'field_sources': sources, 'plugin_version': VERSION}


def validate_compiled(raw, decision, state, remaining):
    if decision['decision'] == 'unknown':
        return unknown(decision['reason'], decision['action'], decision['field_sources'])
    try:
        value = json.loads(raw)
    except (ValueError, TypeError):
        return unknown('compiler_invalid_JSON')
    if not isinstance(value, dict) or set(value) != set(FIELDS):
        return unknown('compiler_invalid_schema')
    if value != decision['action']:
        return unknown('compiler_modified_source_bound_choice')
    checked = analyze(canonical(value), state, remaining)
    if checked['decision'] != 'skip':
        return unknown('compiler_validation_failed')
    for key, sources in decision['field_sources'].items():
        if value[key] is not None and not sources:
            return unknown('compiler_source_missing')
    return {'status': 'validated', 'action': value, 'field_sources': decision['field_sources'], 'plugin_version': VERSION}


def compiler_messages(draft, state, decision):
    return [{'role': 'system', 'content': COMPILER_SYSTEM},
            {'role': 'user', 'content': canonical({'public_state': state, 'complete_draft': draft, 'source_bound_action': decision['action'], 'field_sources': decision['field_sources']})}]


def repair_messages(draft, state, decision, previous):
    return [{'role': 'system', 'content': REPAIR_SYSTEM},
            {'role': 'user', 'content': canonical({'public_state': state, 'complete_draft': draft, 'source_bound_action': decision['action'], 'previous_compiler_response': previous})}]
