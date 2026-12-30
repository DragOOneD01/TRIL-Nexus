"""NEXUS-146R3R1 live first-contact harness (fixes historical manifest check).

R3 failed before entering the session because NEXUS-090R4/run.py `verify()`
pins the repository root `AGENTS.md` hash and that documentation file changed
legitimately after the NEXUS-090R4 release. R3R1 performs its own complete
manifest-chain verification (NEXUS-090R4/R3/R2/R1) and distinguishes:

- runtime-critical files (code, data, manifests, checkpoint): any mismatch
  fails closed; the session is not started;
- documentation files (`.md`): mismatch is recorded explicitly as
  `documentation_drift` and is not treated as a runtime corruption, because no
  documentation file is loaded as executable code.

The validated NEXUS-090R4 open-vocabulary Dialogue runtime is still reused
read-only; no training, no external LLM, no internet, no hardcoded answers.

Owner command:
  .\\.venv-neural\\Scripts\\python.exe -u -B .\\NEXUS-146R3R1\\first_contact.py
      --device cuda --out .\\NEXUS-146R3R1\\runs\\first-contact-1
"""

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
import traceback


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
R4_DIR = ROOT / 'NEXUS-090R4'
R4_RUN = R4_DIR / 'run.py'
MANIFEST_CHAIN = (
    ('NEXUS-090R4', Path('NEXUS-090R4/manifest.json'), 'files'),
    ('NEXUS-090R3', Path('NEXUS-090R3/manifest.json'), 'files'),
    ('NEXUS-090R2', Path('NEXUS-090R2/manifest.json'), 'files'),
    ('NEXUS-090R1', Path('NEXUS-090R1/manifest.json'), 'sources'),
)


HELP = """Comenzi:
  /help      ajutor si exemple de formulari suportate
  /examples  exemple de inventar, intrebari, definitii, memorie
  /state     lumea verificata curenta, tura, folderul sesiunii
  /about     ce stiva ruleaza si ce limite reale are
  /quit      inchide sesiunea (sau scrie quit / exit)

Forme suportate (engleza, vocabular deschis pentru nume de item):
  I have 10 boxes and 10 penguins.
  How many boxes do I have?
  How many penguins do I have?
  In a warehouse are 10 red boxes and 10 yellow boxes. How many boxes are in the warehouse?
  Elin owns 31 marnots.
  How many marnots does Elin have left?
  I have 17 zorvaks.
  How many zorvaks do I have?
  Plivets means hand-carved counting tokens.

Limite reale (fara simulare):
  - nu exista model de identitate/self sau memoria numelui vorbitorului;
  - "How many items in total?" peste tipuri diferite de item nu este suportat
    de nucleul validat; intrebati pe item (boxes, penguins, ...);
  - limbajul ramane in contractul conversational validat; restul iese
    UNRESOLVED cu explicatie, fara raspuns inventat.
  - fara LLM extern, fara internet, fara antrenament."""


EXAMPLES = """Exemple:

# inventar cu obiecte cunoscute si necunoscute:
I have 10 boxes and 10 penguins.
How many boxes do I have?
How many penguins do I have?

# acelasi item, atribute diferite (suma pe acelasi item):
In a warehouse are 10 red boxes and 10 yellow boxes. How many boxes are in the warehouse?

# nume noi de item:
I have 17 zorvaks.
How many zorvaks do I have?
Elin owns 31 marnots.
How many marnots does Elin have left?

# doua cantitati diferite pentru acelasi item:
I have 43 felvins and 27 trelums.
How many felvins do I have?
How many trelums do I have?

# corectii / definitii / context:
I have 21 druvaks.
I have 37 druvoks.
How many druvaks do I have?
Plivets means hand-carved counting tokens."""


ABOUT = """NEXUS-146R3R1 first contact live
- reutilizeaza read-only stiva conversationala validata NEXUS-090R4
  (Dialogue090R4 / Runtime090R4, peste NEXUS-090R3/R2/R1, NEXUS-088/087/086/085,
  memoria asociativa 010 si HRL Frontier istoric);
- checkpoint istoric inghetat NEXUS-090R1 recovery-032.pt; fara antrenament;
- fara LLM extern, fara internet, fara lookup de raspunsuri hardcodate;
- HRL/Frontier si executia nativa raman autoritatea cognitiva;
- starea sesiunii este persistenta in snapshots (folderul sesiunii);
- NU are model invatat de identitate/self si nu raspunde la "cine sunt eu"
  sau "ce poti spune despre tine" ca si cum ar avea constiinta; /about este
  doar metadata transparenta a harness-ului;
- NU suporta suma agregata peste tipuri diferite de item ("items/things in
  total"); suporta inventar pe item, inclusiv acelasi item cu atribute diferite;
- iesirile din contract raman UNRESOLVED, cu explicatie, fara fabricare;
- promotion = NONE; audit semantic uman in asteptare."""


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _verify_historical_manifests():
    """Verify every pinned file in the NEXUS-090R1..R4 manifest chain.

    Runtime-critical mismatches fail closed. Documentation (.md) mismatches are
    recorded explicitly and do not block the executable runtime, which never
    loads documentation files.
    """
    checked = 0
    mismatches = []
    runtime_mismatches = []
    documentation_drift = []
    for version, relative, section in MANIFEST_CHAIN:
        manifest_path = ROOT / relative
        if not manifest_path.is_file():
            runtime_mismatches.append(dict(
                version=version, path=relative.as_posix(), kind='manifest_missing',
                expected=None, actual=None))
            continue
        payload = json.loads(manifest_path.read_text(encoding='utf-8'))
        entries = payload.get(section) or {}
        for path, expected in sorted(entries.items()):
            checked += 1
            target = ROOT / path
            actual = _sha(target) if target.is_file() else None
            expected = str(expected).lower()
            if actual == expected:
                continue
            is_doc = path.casefold().endswith('.md')
            row = dict(version=version, path=path, expected=expected,
                       actual=actual, missing=not target.is_file(),
                       kind='documentation' if is_doc else 'runtime_critical')
            mismatches.append(row)
            if is_doc:
                documentation_drift.append(row)
            else:
                runtime_mismatches.append(row)
    return dict(
        entries_checked=checked,
        mismatches=mismatches,
        runtime_mismatches=runtime_mismatches,
        documentation_drift=documentation_drift,
        runtime_verified=not runtime_mismatches,
        full_manifest_verified=not mismatches,
    )


def _jsonable_event(event):
    verified = event.get('verified_world') or []
    try:
        json.dumps(verified, ensure_ascii=True, allow_nan=False)
        verified_safe = verified
    except (TypeError, ValueError):
        verified_safe = [str(row) for row in verified]
    pending = event.get('pending')
    pending_safe = None
    if isinstance(pending, dict):
        pending_safe = dict(
            turn=pending.get('turn'),
            question=pending.get('question'),
            option_count=len(pending.get('options') or []))
    return dict(
        turn=event.get('turn'),
        input=event.get('input'),
        response=event.get('response'),
        type=event.get('type'),
        world_unchanged=event.get('world_unchanged'),
        verified_world=verified_safe,
        pending=pending_safe,
    )


def _world_text(world):
    if not world:
        return '  (lumea verificata este goala)'
    rows = []
    for op in world:
        kind = op.get('op')
        if kind == 'init':
            rows.append(
                f"  {op.get('quantity')} {op.get('attribute', '')} "
                f"{op.get('item')} (owner={op.get('owner')})")
        else:
            rows.append('  ' + json.dumps(op, ensure_ascii=True, sort_keys=True))
    return '\n'.join(rows)


def _write_report(out, meta, turns, world, elapsed):
    counts = {}
    for row in turns:
        key = str(row.get('type'))
        counts[key] = counts.get(key, 0) + 1
    lines = [
        '# NEXUS-146R3R1 — Live first-contact session (NEXUS-090R4 stack)', '',
        'Exploratory bounded interactive session; not a sealed exam.',
        'capability_result — `NOT_RUN` (interactive session; no sealed exam)',
        f"provenance_status — `{meta.get('provenance_status')}`",
        f"runtime_provenance_status — `{meta.get('runtime_provenance_status')}`",
        'promotion — `NONE`', '',
        '## Stack and integrity', '',
        '- Reused validated stack: `NEXUS-090R4` Dialogue090R4/Runtime090R4 (read-only import)',
        f"- Manifest entries checked: `{meta.get('entries_checked')}`",
        f"- Documentation drift: `{json.dumps(meta.get('documentation_drift'), ensure_ascii=True)}`",
        f"- Runtime-critical mismatches: `{json.dumps(meta.get('runtime_mismatches'), ensure_ascii=True)}`",
        f"- Runtime components verified: `{meta.get('runtime_verified')}`",
        f"- Full historical manifest verified: `{meta.get('full_manifest_verified')}`",
        f"- Checkpoint: `{meta.get('checkpoint_path')}`; sha match end: `{meta.get('checkpoint_match')}`",
        f"- Historical core unchanged (start/end): `{meta.get('core_unchanged_start')}` / `{meta.get('core_unchanged_end')}`",
        f"- Output folder: `{out}`",
        f"- Turns: `{len(turns)}`",
        f"- Event types: `{json.dumps(counts, ensure_ascii=True, sort_keys=True)}`",
        f"- Elapsed seconds: `{round(elapsed, 2)}`",
        '', '## Verified world at end', '', _world_text(world), '',
        '## Turn log', '']
    if turns:
        lines += ['| # | Input | Type | Response |',
                  '|---|---|---|']
        for row in turns:
            text = str(row.get('input', '')).replace('|', '\\|').replace('\n', ' ')
            response = str(row.get('response', '')).replace('|', '\\|').replace('\n', ' ')
            lines.append(
                f"| {row.get('turn')} | {text} | `{row.get('type')}` | {response} |")
    else:
        lines.append('(no turns)')
    lines += [
        '', '## Scope and limits', '',
        '- Live interface reuses the validated NEXUS-090R4 open-vocabulary conversation stack instead of a hand-written narrow parser.',
        '- Supports first-person/keyed inventory claims, unfamiliar item names, quantities, corrections, definitions, contextual questions and session persistence within the bounded historical grammar.',
        '- Does not contain a learned identity/self-model; identity/social questions are out of scope and remain unresolved.',
        '- Cross-item aggregate questions ("how many items in total" over different item kinds) are not supported by the validated core and remain unresolved; per-item questions and same-item attribute sums are the supported route.',
        '- No training, no external LLM, no internet, no hardcoded answer lookup; frozen historical weights; HRL/Frontier remains cognitive authority.',
        '- Documentation drift in the historical manifest (root AGENTS.md changed after NEXUS-090R4) is reported explicitly; runtime code/data/checkpoint hashes are checked separately and fail closed on any mismatch.',
        '- Human semantic audit pending; promotion `NONE`.', '']
    with (out / 'LIVE_REPORT.md').open('x', encoding='utf-8') as stream:
        stream.write('\n'.join(lines) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--verbose', action='store_true',
                        help='print compact JSON diagnostics for each turn')
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-146R3R1/runs')
    started = time.monotonic()

    sys.path.insert(0, str(R4_DIR))
    spec = importlib.util.spec_from_file_location(
        'nexus090r4_owner_release', R4_RUN)
    r4 = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = r4
    spec.loader.exec_module(r4)

    manifest = json.loads(
        (ROOT / 'NEXUS-090R4/manifest.json').read_text(encoding='utf-8'))
    integrity = _verify_historical_manifests()
    checkpoint_info = manifest.get('checkpoint') or {}
    checkpoint_path = ROOT / checkpoint_info.get('path', '')
    checkpoint_match = bool(
        checkpoint_info.get('sha256')
        and checkpoint_path.is_file()
        and _sha(checkpoint_path) == str(checkpoint_info['sha256']).lower())
    if not integrity['runtime_verified']:
        raise RuntimeError(
            'Runtime-critical manifest mismatch; refusing to start: '
            + json.dumps(integrity['runtime_mismatches'], ensure_ascii=True))
    if not checkpoint_match:
        raise RuntimeError(
            f'Frozen checkpoint hash mismatch: {checkpoint_info.get("path")}')

    out.mkdir(parents=True, exist_ok=False)
    core, base, vocabulary, family, head = r4.setup(args.device)
    from dialogue090r4 import Dialogue

    core_ok_start = bool(core.unchanged())
    dialogue = Dialogue(core, base, out)

    print('NEXUS-146R3R1 — first contact live (reuses validated NEXUS-090R4 open-vocabulary dialogue)')
    print(f"checkpoint: {checkpoint_info.get('path')} | step {checkpoint_info.get('step')} | sha_match {checkpoint_match}")
    print(f"manifest entries checked: {integrity['entries_checked']} | runtime verified: {integrity['runtime_verified']}")
    if integrity['documentation_drift']:
        print('documentation drift (non-runtime, recorded): '
              + ', '.join(row['path'] for row in integrity['documentation_drift']))
    print('Comenzi: /help /examples /state /about /quit')
    print('Scop: conversatie de inventar cu vocabular deschis; fara self-model; fara total agregat peste tipuri diferite de item.')
    print('')

    transcript_path = out / 'transcript.jsonl'
    turns = []

    while True:
        try:
            line = input('you> ')
        except (KeyboardInterrupt, EOFError):
            print('')
            break
        text = line.strip()
        if not text:
            continue
        if text.startswith('/'):
            command = text.split()[0].lower()
            if command in ('/quit', '/exit'):
                break
            if command == '/help':
                print(HELP)
                print('')
                continue
            if command in ('/examples',):
                print(EXAMPLES)
                print('')
                continue
            if command == '/about':
                print(ABOUT)
                print('')
                continue
            if command == '/state':
                print(f'Turn: {dialogue.turn}')
                print(f'Session folder: {out}')
                print('Verified world:')
                print(_world_text(list(dialogue.world)))
                print('')
                continue
            print(f'Comanda necunoscuta: {command}. Incercati /help.')
            print('')
            continue
        if text.casefold() in ('quit', 'exit'):
            break
        if len(text) > 1200:
            print('TRIL > Please split this into shorter statements.')
            print('')
            continue
        try:
            before = list(dialogue.world)
            event = dialogue.speak(text)
            response = event.get('response')
            if response is None:
                response = '(no response text)'
            print(f'TRIL > {response}')
            row = _jsonable_event(event)
            row['pid'] = os.getpid()
            row['before_world'] = before
            turns.append(row)
            with transcript_path.open('a', encoding='utf-8') as stream:
                stream.write(json.dumps(row, ensure_ascii=True, allow_nan=False) + '\n')
            if args.verbose:
                print(json.dumps(dict(stage='TURN', **row), ensure_ascii=True,
                                 allow_nan=False), flush=True)
        except Exception:
            detail = traceback.format_exc()
            print('[error] ' + detail.splitlines()[-1])
            row = dict(turn=dialogue.turn, input=text, response=detail,
                       type='error', pid=os.getpid())
            turns.append(row)
            with transcript_path.open('a', encoding='utf-8') as stream:
                stream.write(json.dumps(row, ensure_ascii=True, allow_nan=False) + '\n')
            if args.verbose:
                print(detail, flush=True)
        print('')

    core_ok_end = bool(core.unchanged())
    integrity_end = _verify_historical_manifests()
    checkpoint_match_end = bool(
        checkpoint_path.is_file()
        and _sha(checkpoint_path) == str(checkpoint_info.get('sha256', '')).lower())
    runtime_verified_end = bool(
        integrity_end['runtime_verified']
        and not integrity_end['runtime_mismatches'])
    provenance_status = (
        'VERIFIED'
        if (integrity['full_manifest_verified'] and runtime_verified_end
            and checkpoint_match and checkpoint_match_end
            and core_ok_start and core_ok_end)
        else 'MISMATCH')
    elapsed = time.monotonic() - started
    summary = dict(
        version='NEXUS-146R3R1',
        status='LIVE_SESSION',
        capability_result='NOT_RUN',
        provenance_status=provenance_status,
        runtime_provenance_status=(
            'VERIFIED' if (runtime_verified_end and checkpoint_match
                           and checkpoint_match_end and core_ok_start
                           and core_ok_end) else 'MISMATCH'),
        promotion='NONE',
        note=('Exploratory bounded live first-contact session reusing the '
              'validated NEXUS-090R4 open-vocabulary conversation stack; '
              'no sealed exam; no training; no LLM; no internet.'),
        manifest_version=manifest.get('version'),
        manifest_entries_checked=integrity['entries_checked'],
        manifest_full_verified=integrity['full_manifest_verified'],
        runtime_verified=integrity['runtime_verified'],
        runtime_verified_end=runtime_verified_end,
        runtime_mismatches=integrity['runtime_mismatches'],
        runtime_mismatches_end=integrity_end['runtime_mismatches'],
        documentation_drift=integrity['documentation_drift'],
        documentation_drift_end=integrity_end['documentation_drift'],
        checkpoint_path=checkpoint_info.get('path'),
        checkpoint_sha256=checkpoint_info.get('sha256'),
        checkpoint_match=checkpoint_match,
        checkpoint_match_end=checkpoint_match_end,
        core_unchanged_start=core_ok_start,
        core_unchanged_end=core_ok_end,
        reused_stack='NEXUS-090R4/Dialogue090R4+Runtime090R4',
        output_folder=str(out),
        transcript=str(transcript_path),
        turns=turns,
        verified_world=list(dialogue.world),
        elapsed_seconds=round(elapsed, 3),
    )
    with (out / 'summary.json').open('x', encoding='utf-8') as stream:
        json.dump(summary, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')
    _write_report(out, dict(
        entries_checked=integrity['entries_checked'],
        documentation_drift=integrity['documentation_drift'],
        runtime_mismatches=integrity['runtime_mismatches'],
        runtime_verified=integrity['runtime_verified'],
        full_manifest_verified=integrity['full_manifest_verified'],
        checkpoint_path=checkpoint_info.get('path'),
        checkpoint_match=checkpoint_match_end,
        core_unchanged_start=core_ok_start,
        core_unchanged_end=core_ok_end,
        provenance_status=provenance_status,
        runtime_provenance_status=summary['runtime_provenance_status']),
        turns, list(dialogue.world), elapsed)
    print(f'Sesiune salvata in: {out}')
    print(f"provenance_status={provenance_status} | "
          f"runtime_provenance_status={summary['runtime_provenance_status']} | "
          f"capability_result=NOT_RUN | promotion=NONE")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
