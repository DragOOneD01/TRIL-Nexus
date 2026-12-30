"""NEXUS-146R3 live first-contact harness (reuses validated NEXUS-090R4 stack).

What went wrong in NEXUS-146R2 first_contact.py:
- it loaded only the narrow NEXUS-136R4 concept model + custom template parser;
- it required "<owner> has <number> <color> <item>" and knew only the six
  corpus items / four colors, so first-person "I have ...", arbitrary item
  names and normal open-vocabulary phrases were rejected before cognition.

R3 replaces the live interface with the already validated historical
NEXUS-090R4 open-vocabulary Dialogue runtime (read-only import): first-person
statements, arbitrary/unfamiliar item names, quantities, corrections,
definitions, contextual questions, persistent session snapshots, native
HRL/Frontier structured execution.  No training, no external LLM, no internet,
no hardcoded answers.  Out-of-grammar input (including identity/self-model
questions and cross-item aggregate "items in total" questions not supported by
the validated core) is reported honestly as unresolved; nothing is fabricated.

Owner command:
  .\\.venv-neural\\Scripts\\python.exe -u -B .\\NEXUS-146R3\\first_contact.py
      --device cuda --out .\\NEXUS-146R3\\runs\\first-contact-1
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


ABOUT = """NEXUS-146R3 first contact live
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


def _jsonable_event(event):
    """Keep only JSON-safe, bounded fields for the wrapper transcript."""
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
        '# NEXUS-146R3 — Live first-contact session (NEXUS-090R4 stack)', '',
        'Exploratory bounded interactive session; not a sealed exam.',
        'capability_result — `NOT_RUN` (interactive session; no sealed exam)',
        f"provenance_status — `{'VERIFIED' if meta.get('provenance_ok') else 'UNKNOWN'}`",
        'promotion — `NONE`', '',
        '## Stack and integrity', '',
        f"- Reused validated stack: `NEXUS-090R4` Dialogue090R4/Runtime090R4 (read-only import)",
        f"- Manifest verify: `{meta.get('manifest_verified')}`",
        f"- Manifest version: `{meta.get('manifest_version')}`",
        f"- Checkpoint: `{meta.get('checkpoint_path')}`; sha match: `{meta.get('checkpoint_match')}`",
        f"- Historical core unchanged (start/end): `{meta.get('core_unchanged_start')}` / `{meta.get('core_unchanged_end')}`",
        f"- Output folder: `{out}`",
        f"- Turns: `{len(turns)}`",
        f"- Event types: `{json.dumps(counts, ensure_ascii=True, sort_keys=True)}`",
        f"- Elapsed seconds: `{round(elapsed, 2)}`",
        '', '## Verified world at end', '', _world_text(world), '',
        '## Turn log', '']
    if turns:
        lines += ['| # | Input | Type | Response |',
                  '|---:|---|---|---|']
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
        parser.error('--out must be a child of NEXUS-146R3/runs')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()

    # Configure paths exactly like executing NEXUS-090R4/run.py directly.
    sys.path.insert(0, str(R4_DIR))
    spec = importlib.util.spec_from_file_location(
        'nexus090r4_owner_release', R4_RUN)
    r4 = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = r4
    spec.loader.exec_module(r4)

    manifest = r4.verify()
    checkpoint_info = manifest.get('checkpoint') or {}
    checkpoint_path = ROOT / checkpoint_info.get('path', '')
    checkpoint_match = bool(
        checkpoint_path.is_file()
        and _sha(checkpoint_path) == checkpoint_info.get('sha256'))
    core, base, vocabulary, family, head = r4.setup(args.device)
    from dialogue090r4 import Dialogue

    core_ok_start = bool(core.unchanged())
    dialogue = Dialogue(core, base, out)

    print('NEXUS-146R3 — first contact live (reuses validated NEXUS-090R4 open-vocabulary dialogue)')
    print(f"checkpoint: {checkpoint_info.get('path')} | step {checkpoint_info.get('step')} | sha_match {checkpoint_match}")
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
    checkpoint_match_end = bool(
        checkpoint_path.is_file()
        and _sha(checkpoint_path) == checkpoint_info.get('sha256'))
    provenance_ok = bool(
        checkpoint_match and checkpoint_match_end
        and core_ok_start and core_ok_end)
    elapsed = time.monotonic() - started
    summary = dict(
        version='NEXUS-146R3',
        status='LIVE_SESSION',
        capability_result='NOT_RUN',
        provenance_status='VERIFIED' if provenance_ok else 'UNKNOWN',
        promotion='NONE',
        note=('Exploratory bounded live first-contact session reusing the '
              'validated NEXUS-090R4 open-vocabulary conversation stack; '
              'no sealed exam; no training; no LLM; no internet.'),
        manifest_version=manifest.get('version'),
        manifest_verified=True,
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
        manifest_verified=True,
        manifest_version=manifest.get('version'),
        checkpoint_path=checkpoint_info.get('path'),
        checkpoint_match=checkpoint_match_end,
        core_unchanged_start=core_ok_start,
        core_unchanged_end=core_ok_end,
        provenance_ok=provenance_ok), turns, list(dialogue.world), elapsed)
    print(f'Sesiune salvata in: {out}')
    print(f"provenance_status={'VERIFIED' if provenance_ok else 'UNKNOWN'} | "
          f"capability_result=NOT_RUN | promotion=NONE")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
