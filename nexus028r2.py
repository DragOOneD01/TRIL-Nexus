"""Consolă TRIL-Nexus cu răspunsuri pentru interlocutor și diagnostic pe disc."""

import argparse
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import sys
import time
import traceback

import torch

import nexus028r1 as parent


NAME = 'NEXUS-028R2-CONVERSATION-CONSOLE'


def request_from_text(text):
    if text.startswith('{'):
        value = json.loads(text)
        if not isinstance(value, dict):
            raise ValueError('Expected a request object')
        return value
    if text.startswith(('graph ', 'english ')):
        command, payload = text.split(' ', 1)
        return {'evidence': {**json.loads(payload), 'kind': 'road' if command == 'graph' else 'english'}}
    if text.startswith('native:'):
        return {'evidence': {'kind': 'math', 'expression': text[7:].strip()}}
    return {'text': text}


def expression(plan):
    value = 'valoarea dată' if plan.get('value') is None else str(plan['value'])
    for operation in plan['ops']:
        value = f'{operation}({value})'
    return value


def native_sentence(native):
    answer, kind = native.get('answer'), native.get('kind')
    if kind == 'road':
        if native.get('route_state') == 'unreachable':
            return 'În graful furnizat, nu există o rută în direcția cerută.'
        return f'În graful furnizat, distanța este de {answer} muchii.'
    if kind == 'route_cost':
        if native.get('route_state') == 'unreachable':
            return 'În graful furnizat, ruta este inaccesibilă, deci nu are un cost calculabil.'
        return f'Costul traseului din graful furnizat este {answer}.'
    if kind == 'class' and answer:
        bindings = ', '.join(f'„{entity}” la categoria „{category}”'
                             for entity, category in dict.fromkeys(map(tuple, answer)))
        return f'Din premisele confirmate rezultă următoarea încadrare: {bindings}.'
    if kind == 'math' and answer is not None:
        return f'Rezultatul este {answer}.'
    return 'Am nevoie de mai multe informații pentru a răspunde.'


class Conversation:
    def __init__(self, session):
        self.session = session
        self.awaiting_confirmation = None

    def present(self, reply):
        status = reply['status']
        native = reply.get('native') or {}
        plan = reply.get('plan')
        if status == 'MISSING_VALUE':
            field = reply.get('field') or native.get('field')
            if field == 'rate':
                return 'Care este costul pe muchie? Trimite din nou cererea completă cu această valoare.'
            if plan:
                return f'Am interpretat calculul ca {expression(plan)}. Ce număr să folosesc?'
            return 'Ce valoare vrei să folosesc?'
        if reply.get('path') == 'attributed_sources':
            source = (reply.get('source_result') or {}).get('recommended') or {}
            if source.get('text') and source.get('source_url'):
                return f'Am găsit această definiție posibilă: „{source["text"]}”\nSursă: {source["source_url"]}'
            result = reply.get('source_result') or {}
            program = result.get('program')
            if program:
                description = program if isinstance(program, str) else ', apoi '.join(program)
                return f'Pe baza dovezilor disponibile, am asociat termenul cu „{description}”.'
            return 'Dovezile disponibile nu sunt suficiente pentru o definiție sigură. Poți preciza sensul sau contextul?'
        if status == 'OK' and native.get('skills'):
            return 'Procedurile disponibile sunt ' + ', '.join(sorted(native['skills'])) + '.'
        if reply.get('conditional_on_proposal') and plan:
            kind = plan['kind']
            if kind in ('class', 'road'):
                rendering = reply.get('realization') or {}
                unreachable = native.get('route_state') == 'unreachable'
                if (status != 'ANSWER' or len({str(query) for query in plan['queries']}) != len(plan['queries'])
                        or (not unreachable and not rendering.get('copy_conserved'))):
                    return ('Nu am înțeles sigur relațiile din întrebare. '
                            'Poți reformula în două propoziții, cu situația descrisă întâi și întrebarea la final?')
                self.awaiting_confirmation = native
                if kind == 'road':
                    links = ', '.join(f'de la „{start}” la „{end}”' for start, end in plan['facts'])
                    start, end = plan['queries'][0]
                    return (f'Am înțeles că legăturile merg {links} și că vrei ruta de la „{start}” '
                            f'la „{end}”. Am înțeles corect?')
                facts = ', '.join(f'„{entity}” este de tip „{category}”' for entity, category in plan['facts'])
                queries = ', '.join(f'„{category}”' for category in plan['queries'])
                return (f'Am înțeles descrierea așa: {facts}. Vrei să afli cine sau ce se încadrează '
                        f'la {queries}. Am înțeles corect?')
            if kind == 'math' and status == 'ANSWER':
                return f'Dacă te refereai la calculul {expression(plan)}, rezultatul este {native["answer"]}.'
        if status == 'ANSWER':
            return native_sentence(native)
        if status in ('ABSTAIN', 'PARTIAL', 'UNKNOWN'):
            return 'Nu am suficiente informații ca să dau un răspuns complet. Poți preciza ce date am la dispoziție?'
        return 'Nu am înțeles sigur ce vrei să afli. Poți reformula întrebarea?'

    def turn(self, text):
        pending = self.awaiting_confirmation
        self.awaiting_confirmation = None
        choice = text.casefold().strip().rstrip('.!').strip()
        if pending is not None and choice in ('da', 'yes', 'nu', 'no'):
            confirmed = choice in ('da', 'yes')
            message = native_sentence(pending) if confirmed else 'În regulă. Cum ar trebui să înțeleg întrebarea?'
            return message, {'confirmation': confirmed, 'native': pending}
        reply = self.session.turn(**request_from_text(text))
        return self.present(reply), reply


def console(session, log, deadline):
    conversation = Conversation(session)
    print('TRIL-Nexus: Scrie întrebarea ta. Pentru a încheia, scrie „ieșire”.', flush=True)
    while time.monotonic() < deadline:
        try:
            text = input('Tu: ').strip()
        except EOFError:
            return
        if text.casefold() in ('ieșire', 'iesire', 'quit'):
            return
        if not text:
            continue
        if time.monotonic() >= deadline:
            break
        try:
            with redirect_stdout(log):
                message, trace = conversation.turn(text)
        except (ValueError, TypeError) as exc:
            message = 'Nu am putut interpreta această cerere. Poți reformula întrebarea?'
            trace = {'error': str(exc)}
        except RuntimeError as exc:
            message = 'Am întâmpinat o eroare în timp ce căutam răspunsul. Detaliile sunt în jurnalul sesiunii.'
            trace = {'error': str(exc), 'traceback': traceback.format_exc()}
        with (session.a.run / 'turns.jsonl').open('a', encoding='utf-8') as turns:
            print(json.dumps({'text': text, 'message': message, 'trace': trace}, ensure_ascii=False), file=turns)
        print(f'TRIL-Nexus: {message}', flush=True)
    print('TRIL-Nexus: Timpul alocat sesiunii a expirat.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--online', action='store_true', help='Permite căutarea în surse publice în această sesiune')
    a = parser.parse_args()
    os.chdir(parent.ROOT)
    a.previous, a.checkpoints, a.parent = parent.b.IR2, Path('runs'), parent.old.R3RUN
    a.threads, a.eval_batch, a.history_cases = 4, 12, 8
    a.steps, a.seconds_per_item, a.r2_report = 4_000_000, 15.0, None
    a.term_budget, a.docs_per_provider, a.study_budget = 9, 1, 16
    a.network_budget, a.no_formal, a.offline = 12, False, not a.online
    a.run = Path('runs') / NAME / str(time.time_ns())
    a.run.mkdir(parents=True, exist_ok=False)
    report = {'stage': NAME, 'status': 'BLOCKED', 'run_id': a.run.name, 'argv': sys.argv,
              'configuration': {key: str(value) if isinstance(value, Path) else value for key, value in vars(a).items()},
              'parents': {'entry_point': 'nexus028r1.py', '028_interface': parent.CHECKPOINT_SHA,
                          '027R3_summary': parent.old.R3HASH},
              'core_weight_updates': 0, 'interface_updates': 0, 'promotion': {'approved': False},
              'gates': {'retention': None, 'independent_exam': None, 'live_acquisition': None}}
    protected = {}
    start = time.monotonic()
    print('TRIL-Nexus: Verific fișierele și încarc modelele locale. Prima verificare poate dura.', flush=True)
    try:
        protected = {p.relative_to(parent.ROOT).as_posix(): parent.digest(p) for p in parent.protected_paths(a.run)}
        parent.b.write(a.run / 'protected_before.json', {'schema': 1, 'sha256': protected})
        report['snapshot_seconds'] = round(time.monotonic() - start, 2)
        report['parents']['028R1_source'] = protected['nexus028r1.py']
        if a.device == 'cuda':
            total = torch.cuda.get_device_properties(0).total_memory
            torch.cuda.set_per_process_memory_fraction(min(1.0, 2 * 1024**3 / total), 0)
        with (a.run / 'diagnostics.log').open('x', encoding='utf-8') as log:
            with redirect_stdout(log):
                x, _, args = parent.load(a, report)
            output = sys.stdout

            def ask(message):
                with redirect_stdout(output):
                    return input(message)

            session = parent.Session(*args, ask=ask)
            models = {**x.models, 'investigator': x.inv, 'premise': x.ver, 'evidence': x.ev,
                      'academy': args[4].model, 'interface': args[2]}
            frozen = {key: parent.b.tensor_hash(model) for key, model in models.items()}
            try:
                console(session, log, time.monotonic() + 600)
            finally:
                session.save(a.run)
                report['source_acquisition'] = session.source_report
                report['gates']['frozen_weights'] = frozen == {
                    key: parent.b.tensor_hash(model) for key, model in models.items()}
        report['status'] = 'SESSION_COMPLETE'
    except KeyboardInterrupt:
        report['status'] = 'INTERRUPTED'
    except Exception as exc:
        report.update(status='ERROR', error=str(exc), traceback=traceback.format_exc())
        print('TRIL-Nexus: Sesiunea nu a putut continua. Cauza este în raportul de diagnostic.', flush=True)
    finally:
        changed = []
        for path, expected in protected.items():
            try:
                matches = parent.digest(Path(path)) == expected
            except OSError:
                matches = False
            if not matches:
                changed.append(path)
        report['gates']['protected_integrity'] = (not changed) if protected else None
        report['integrity_failures'] = changed
        report['seconds'] = round(time.monotonic() - start, 2)
        if a.device == 'cuda' and torch.cuda.is_initialized():
            report['cuda_peak_allocated_bytes'] = torch.cuda.max_memory_allocated()
        if changed or report['gates'].get('frozen_weights') is False:
            report['status'] = 'INTEGRITY_FAILURE'
            print('TRIL-Nexus: Verificarea de integritate a eșuat. Consultă raportul sesiunii.', flush=True)
        parent.b.write(a.run / 'summary.json', report)
        print(f'Raportul sesiunii: {a.run / "summary.json"}', flush=True)
    return int(report['status'] not in ('SESSION_COMPLETE', 'INTERRUPTED'))


if __name__ == '__main__':
    raise SystemExit(main())
