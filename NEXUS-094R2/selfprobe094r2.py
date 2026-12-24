"""NEXUS-094R2 formal self-probe diagnostic. No training or weight updates.

The probe sends formal frame sequences directly through the oracle entry of
Contact094, so the English translator is bypassed on the request side.  It
records what the frozen cognitive runtime grounds and executes, and separately
what the selected translator can realize back into English.  Probe expectations
are a diagnostic test oracle, never used by runtime inference.
"""

import math
from pathlib import Path

import torch

from cognition094 import CALIBRATION_WIDTH, Contact094, PARENT, PARENT_SHA, clean, inventory
from corpus091r3 import load, sha, write
from language093 import flatten, read_frames, tokens
from language094 import Translator094
from train094 import parent as parent093


def load_model(core, fit_dir=None):
    """Load the parent 093 model or a development-selected 094/094R1 checkpoint."""
    if fit_dir is None:
        model = parent093(core).eval()
        return model, dict(source='parent-093', path=str(PARENT), sha256=PARENT_SHA,
                           version='NEXUS-093', step=2048)
    fit_dir = Path(fit_dir).resolve()
    result = load(fit_dir / 'training.json')
    if result.get('status') != 'TRAINED_DIAGNOSTIC':
        raise ValueError('Self-probe requires a TRAINED_DIAGNOSTIC fit directory')
    picked = result.get('selection') or {}
    path = Path(picked['path'])
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != picked.get('sha256') or digest != receipt:
        raise ValueError(f'Selected checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') not in ('NEXUS-094', 'NEXUS-094R1'):
        raise ValueError('Checkpoint is outside the 094/094R1 lineage')
    if record.get('parent') != PARENT_SHA:
        raise ValueError('Checkpoint does not descend from the protected 093 parent')
    model = Translator094(record['vocabulary'], core.engine.academy).to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.calibration_threshold = record.get('calibration_threshold')
    model.calibration = record.get('calibration')
    model.calibration_width = record.get('calibration_width', CALIBRATION_WIDTH)
    model.eval()
    return model, dict(source='selected-fit', fit_dir=str(fit_dir),
                       path=str(path), sha256=digest,
                       version=record.get('version'), step=picked.get('step'),
                       calibration_threshold=record.get('calibration_threshold'))


def formal_text(frames):
    return ' '.join(flatten(frames)) if frames else 'formal-native-probe'


def build_sessions(records):
    skills = [['@claim', r['status'], r['id']] for r in records if r['group'] == '@skills']
    limits = [['@claim', r['status'], r['id']] for r in records if r['group'] == '@limits']
    dynamic_record = dict(id='probe-telemetry', description='Self-probe diagnostic capability',
                          group='@skills', status='@shown', metric=[1, 1],
                          evidence={'kind': 'self_probe_diagnostic'},
                          mechanism='Diagnostic-only record in a fresh isolated session',
                          limitations='Not a claim about the live runtime', checkpoint=None,
                          conditions='NEXUS-094R2 formal self-probe')
    dynamic_records = [*records, dynamic_record]
    dynamic_skills = [['@claim', r['status'], r['id']]
                      for r in dynamic_records if r['group'] == '@skills']
    init = {'op': 'init', 'owner': 'i', 'item': 'cups', 'quantity': 12}
    goal = {'op': 'current', 'owner': 'i', 'item': 'cups'}
    return [
        dict(group='self_inventory', records=records, steps=[
            dict(id='identity', frames=[['@ask', '@self', '@identity']],
                 expected=[['@read', '@self', '@identity', 'tril-nexus']]),
            dict(id='skills', frames=[['@ask', '@self', '@skills']], expected=skills),
            dict(id='limits', frames=[['@ask', '@self', '@limits']], expected=limits),
            dict(id='turn_without_fact', frames=[['@ask', '@self', '@turn']],
                 expected=[['@missing', '@self', '@turn']]),
            dict(id='contact_open', frames=[['@contact', '@open']],
                 expected=[['@contact', '@open']]),
            dict(id='contact_ack', frames=[['@contact', '@ack']],
                 expected=[['@contact', '@ack']]),
            dict(id='contact_close', frames=[['@contact', '@close']],
                 expected=[['@contact', '@close']]),
            dict(id='user_claim_rejected', frames=[['@claim', '@shown', 'inventory']],
                 expected=[]),
        ]),
        dict(group='fact_lifecycle', records=records, steps=[
            dict(id='assert', frames=[['@assert', '@user', 'marker', 'amber']],
                 expected=[['@read', '@user', 'marker', 'amber']]),
            dict(id='ask', frames=[['@ask', '@user', 'marker']],
                 expected=[['@read', '@user', 'marker', 'amber']]),
            dict(id='turn', frames=[['@ask', '@self', '@turn']],
                 expected=[['@read', '@user', 'marker', 'amber']]),
            dict(id='conflicting_assert', frames=[['@assert', '@user', 'marker', 'cobalt']],
                 expected=[['@clarify', '@user', 'marker']]),
            dict(id='correct', frames=[['@correct', '@user', 'marker', 'cedar']],
                 expected=[['@read', '@user', 'marker', 'cedar']]),
            dict(id='ask_after_correct', frames=[['@ask', '@user', 'marker']],
                 expected=[['@read', '@user', 'marker', 'cedar']]),
            dict(id='turn_after_correct', frames=[['@ask', '@self', '@turn']],
                 expected=[['@read', '@user', 'marker', 'cedar']]),
        ]),
        dict(group='mutation_all', records=records, steps=[
            dict(id='skills', frames=[['@ask', '@self', '@skills']], expected=skills),
        ]),
        dict(group='mutation_one', records=[records[0]], steps=[
            dict(id='skills', frames=[['@ask', '@self', '@skills']],
                 expected=[['@claim', records[0]['status'], records[0]['id']]]),
        ]),
        dict(group='mutation_empty', records=[], steps=[
            dict(id='skills', frames=[['@ask', '@self', '@skills']],
                 expected=[['@missing', '@self', '@skills']]),
        ]),
        dict(group='mutation_dynamic', records=dynamic_records, steps=[
            dict(id='skills', frames=[['@ask', '@self', '@skills']], expected=dynamic_skills),
        ]),
        dict(group='native_inventory', records=records, world=[init], steps=[
            dict(id='current_cups', frames=[], inventory_ops=[goal], expected=[],
                 expect_native=dict(status='EXECUTED', answer=12)),
        ]),
    ]


def summarize_event(step, event):
    response = [list(frame) for frame in (event.get('response_frames') or [])]
    realization = event.get('realization')
    if not isinstance(realization, dict):
        realization = {}
    diagnostic = event.get('inventory_diagnostic') or {}
    trial = diagnostic.get('trial') or {}
    native = trial.get('native') or {}
    expected_native = step.get('expect_native')
    native_ok = (None if expected_native is None else
                 native.get('status') == expected_native.get('status')
                 and native.get('answer') == expected_native.get('answer'))
    roundtrip = realization.get('roundtrip')
    return dict(
        group=step.get('group', ''),
        id=step['id'],
        input=event.get('input'),
        oracle_frames=[list(frame) for frame in step['frames']],
        expected_frames=[list(frame) for frame in step['expected']],
        response_frames=response,
        grounding_ok=(response == [list(frame) for frame in step['expected']]),
        realized=bool(event.get('realized')),
        realization_text=realization.get('text'),
        realization_roundtrip=roundtrip,
        realization_roundtrip_ok=bool(roundtrip == response and response),
        realization_support=realization.get('support'),
        realization_forward_nll=realization.get('forward_nll'),
        realization_reverse_nll=realization.get('reverse_nll'),
        response=event.get('response'),
        world_unchanged=bool(event.get('world_unchanged')),
        native_status=native.get('status'),
        native_answer=native.get('answer'),
        native_ok=native_ok,
        evidence_count=len(event.get('evidence') or []),
        commit_mode=event.get('commit_mode'),
        supported=bool(event.get('supported')),
        dimensions=event.get('dimensions'),
    )


def run_probe(core, base, model, folder, model_info, emit):
    records = inventory()
    sessions = build_sessions(records)
    results = []
    for session in sessions:
        contact = Contact094(core, base, folder / 'dialogues' / session['group'],
                             session['records'], model, route='native')
        if session.get('world') is not None:
            contact.dialogue.world = list(session['world'])
        for step in session['steps']:
            frames = [list(frame) for frame in step['frames']]
            ops = [dict(op) for op in step.get('inventory_ops', ())]
            oracle = dict(frames=frames, inventory=ops, source='self_probe_oracle')
            event = contact.speak(formal_text(frames) if frames else 'formal-native-probe', oracle)
            row = summarize_event(dict(step, group=session['group']), event)
            results.append(row)
            emit('PROBE', group=session['group'], id=step['id'],
                 grounding_ok=row['grounding_ok'], realized=row['realized'],
                 roundtrip_ok=row['realization_roundtrip_ok'],
                 native_status=row['native_status'], native_answer=row['native_answer'],
                 response_frames=row['response_frames'],
                 realization_text=row['realization_text'])
    write(folder / 'probes.json', results)
    return results


def summarize(results, model_info):
    total = len(results)
    grounding_ok = sum(int(row['grounding_ok']) for row in results)
    with_response = [row for row in results if row['response_frames']]
    realization_verified = sum(int(row['realized']) for row in with_response)
    roundtrip_ok = sum(int(row['realization_roundtrip_ok']) for row in with_response)
    native_rows = [row for row in results if row['native_ok'] is not None]
    groups = {}
    for row in results:
        bucket = groups.setdefault(row['group'], dict(total=0, grounding_ok=0,
                                                      realized=0, roundtrip_ok=0,
                                                      world_unchanged=0))
        bucket['total'] += 1
        bucket['grounding_ok'] += int(row['grounding_ok'])
        bucket['realized'] += int(row['realized'])
        bucket['roundtrip_ok'] += int(row['realization_roundtrip_ok'])
        bucket['world_unchanged'] += int(row['world_unchanged'])
    by_id = {(row['group'], row['id']): row for row in results}
    self_report = {}
    for key in (('self_inventory', 'identity'), ('self_inventory', 'skills'),
                ('self_inventory', 'limits'), ('mutation_dynamic', 'skills')):
        row = by_id.get(key)
        if row:
            self_report['.'.join(key)] = dict(
                formal_frames=row['response_frames'],
                grounding_ok=row['grounding_ok'],
                realized=row['realized'],
                realization_text=row['realization_text'],
                realization_roundtrip_ok=row['realization_roundtrip_ok'])
    return clean(dict(
        version='NEXUS-094R2',
        status='SELF_PROBE_COMPLETE',
        promotion='NONE',
        teacher_calls=0,
        model=model_info,
        totals=dict(steps=total, grounding_ok=grounding_ok,
                    grounding_failed=total - grounding_ok,
                    steps_with_response=len(with_response),
                    realization_verified=realization_verified,
                    realization_roundtrip_ok=roundtrip_ok,
                    native_checks=len(native_rows),
                    native_ok=sum(int(bool(row['native_ok'])) for row in native_rows),
                    world_unchanged=sum(int(row['world_unchanged']) for row in results)),
        groups=groups,
        self_report=self_report,
        core_grounding_intact=(grounding_ok == total),
        realization_roundtrip_intact=(roundtrip_ok == len(with_response)),
        limits=[
            'Diagnostic only; no training, optimizer step or weight update.',
            'Probe frames are supplied through the oracle entry; the English '
            'translator is bypassed on the request side.',
            'Expectations are a diagnostic test oracle, not runtime inference.',
            'The model realization path is still the selected neural translator.',
            'A diagnostic completion is not a promotion or an exam PASS.',
        ]))


def write_report(folder, summary, results):
    lines = ['# NEXUS-094R2 — formal self-probe', '',
             'Diagnostic only. No training or weight update. Promotion — none.', '',
             f"Model source — {summary['model'].get('source')} "
             f"({summary['model'].get('version')}, step {summary['model'].get('step')})", '',
             f"Totals — {summary['totals']}", '',
             '| Group | Step | Grounding | Realized | Roundtrip | Native | Response frames | Realization |',
             '|---|---|---:|---:|---:|---|---|---|']
    for row in results:
        frames = str(row['response_frames']).replace('|', '/')
        text = str(row['realization_text'] or '').replace('|', '/')
        lines.append(
            f"| {row['group']} | {row['id']} | {'yes' if row['grounding_ok'] else 'NO'} "
            f"| {'yes' if row['realized'] else 'no'} "
            f"| {'yes' if row['realization_roundtrip_ok'] else 'no'} "
            f"| {row['native_status'] or '-'} | {frames} | {text} |")
    lines += ['', '## Formal self-report', '']
    for key, value in summary['self_report'].items():
        lines.append(f"- **{key}**: frames={value['formal_frames']}; "
                     f"grounding_ok={value['grounding_ok']}; realized={value['realized']}; "
                     f"text={value['realization_text']!r}")
    lines += ['', '## Interpretation', '',
              f"Core formal grounding intact: {summary['core_grounding_intact']}. "
              f"Realization roundtrip intact: {summary['realization_roundtrip_intact']}.", '',
              'A failed grounding row points at the frozen native/grounding interface; '
              'a grounding pass with failed realization points at the neural reverse '
              'translator. This probe does not diagnose why a training loss failed; '
              'it separates the cognitive core from the language interface.']
    with (folder / 'REPORT.md').open('x', encoding='utf-8') as stream:
        stream.write('\n'.join(lines) + '\n')
