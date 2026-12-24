"""Type-constrained translation diagnostic for the frozen 028R3 candidate."""

import argparse
from contextlib import redirect_stdout
import os
from pathlib import Path
import re
import sys
import time
import traceback

import torch

import nexus028 as old
import nexus028r1 as parent
import nexus028r1_validation as legacy_validation
import nexus028r3 as previous
import nexus028r3_contract as contract
import nexus028r4_diagnostic as diagnostic


NAME = 'NEXUS-028R5-TYPED-DECODER'
NATURAL = re.compile(r'[0-9]{1,5}')
LABEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9-]{0,30}')
UNIT_MARKERS = tuple(contract.unit_token(unit) for unit in contract.UNITS)


def quantity_next(tokens):
    index, depth, steps = 1, 0, 0
    while index < len(tokens):
        token = tokens[index]
        index += 1
        if token == '@lit':
            if index == len(tokens):
                return (), NATURAL
            index += 1
        if token in ('@lit', '@missing'):
            if index == len(tokens):
                return UNIT_MARKERS, None
            index += 1
            depth += 1
            steps += 1
        elif token == '@out':
            if index == len(tokens):
                return UNIT_MARKERS, None
            if index + 1 == len(tokens):
                return ('@end',), None
            return ('<eos>',), None
        else:
            depth -= 1
            steps += 1
    markers = []
    if steps < 7:
        # A new quantity requires enough slots for future binary reductions.
        if steps + depth + 1 <= 7:
            markers.extend(('@lit', '@missing'))
        if depth >= 2:
            markers.extend('@calc:' + op for op in contract.OPERATIONS)
    if depth == 1:
        markers.append('@out')
    return tuple(markers), None


def graph_next(tokens):
    is_road = tokens[0] == '@road'
    index, facts, queries = 1, 0, 0
    while index < len(tokens):
        token = tokens[index]
        index += 1
        if token == '@end':
            return ('<eos>',), None
        arity = 2 if token == '@fact' or is_road else 1
        if len(tokens) - index < arity:
            return (), LABEL
        index += arity
        if token == '@fact':
            facts += 1
        else:
            queries += 1
    markers = []
    if facts < 12 and not queries:
        markers.append('@fact')
    if facts and queries < (1 if is_road else 6):
        markers.append('@ask')
    if queries:
        markers.append('@end')
    return tuple(markers), None


def admissible(prefix):
    if prefix[0] == '@quantity':
        return quantity_next(prefix)
    if prefix[0] in ('@class', '@road'):
        return graph_next(prefix)
    if prefix[0] == '@math' and prefix[-1] == '@value':
        return ('@missing',), NATURAL
    return None


@torch.no_grad()
def decode(session, text):
    row = old.row('@forward', text, [], 'interactive')
    source = row['source']
    if len(source) > old.LIMIT:
        return {'tokens': [], 'terminated': False, 'reason': 'sequence exceeds bound'}
    features, _ = old.academy_features(session.semantic, [row], session.x.device)
    s, h, ac, _, _ = old.batch(session.vocab, [row], features, session.x.device)
    model, vocab = session.model, session.vocab
    memory, pad = model.encode(s, h, ac)
    state = torch.ones((1, 1), dtype=torch.long, device=session.x.device)
    prefix, interventions, scores = [], [], []
    for position in range(80):
        logits = torch.log_softmax(model.decode(memory, pad, state)[0, -1], dim=0)
        preferred = int(logits.argmax())
        chosen = preferred
        allowed = admissible(prefix) if prefix else None
        if allowed is not None:
            markers, pattern = allowed
            choices = [vocab.stoi[marker] for marker in markers if marker in vocab.stoi]
            if pattern is not None:
                choices.extend(vocab.n + i for i, word in enumerate(source) if i and pattern.fullmatch(word))
            if not choices:
                return {'tokens': prefix, 'terminated': False, 'reason': 'no admissible token or copied operand',
                        'interventions': interventions}
            choice = torch.tensor(choices, device=logits.device)
            chosen = choices[int(logits[choice].argmax())]
        if chosen != preferred:
            interventions.append({'position': position,
                                  'preferred': vocab.output([preferred], source) or ['<eos>'],
                                  'selected': vocab.output([chosen], source) or ['<eos>']})
        scores.append(float(logits[chosen].exp()))
        if chosen == vocab.stoi['<eos>']:
            return {'tokens': prefix, 'terminated': True, 'confidence': min(scores),
                    'interventions': interventions}
        prefix.extend(vocab.output([chosen], source))
        state = torch.cat((state, torch.tensor([[chosen]], device=state.device)), dim=1)
    return {'tokens': prefix, 'terminated': False, 'reason': 'decoding budget exhausted', 'interventions': interventions}


class Session(previous.Session):
    def propose(self, text):
        sequence = None
        try:
            sequence = decode(self, text)
            plan = contract.parse(sequence, self.x)
            if plan['kind'] == 'class' and len(set(plan['queries'])) != len(plan['queries']):
                raise ValueError('The proposal repeats a class query.')
            if plan['kind'] == 'research' and not re.fullmatch(r'[A-Za-z]+(?:[ -][A-Za-z]+){0,5}', plan['term']):
                raise ValueError('The proposed search term has an unsupported form.')
            return {'sequence': sequence, 'plan': plan}
        except (ValueError, RuntimeError) as exc:
            return {'sequence': sequence, 'plan': None, 'error': str(exc)}

    def turn(self, text='', evidence=None):
        if (evidence is None and isinstance(text, str) and text.strip().startswith('value:')
                and self.dialogue.get(previous.QUANTITY_PENDING) is None
                and self.dialogue.get(parent.PENDING) is None):
            self.turn_count += 1
            reply = {'status': 'CLARIFY', 'path': 'dialogue_operand', 'reason': 'no_pending_operand'}
            self.dialogue.put(f'028r1/turn/{self.turn_count}', {'text': text, 'reply': reply})
            return reply
        return super().turn(text, evidence)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', default=diagnostic.CANDIDATE, type=Path)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--exam', action='store_true', help='Repeat the 028R4 diagnostic as a regression check')
    parser.add_argument('--retention', action='store_true', help='Repeat archived integrated retention')
    a = parser.parse_args()
    a.candidate = a.candidate.resolve()
    os.chdir(parent.ROOT)
    a.previous, a.checkpoints, a.parent = old.b.IR2, Path('runs'), old.R3RUN
    a.threads, a.eval_batch, a.history_cases = 4, 12, 8
    a.steps, a.seconds_per_item, a.r2_report = 4_000_000, 15.0, None
    a.term_budget, a.docs_per_provider, a.study_budget = 9, 1, 16
    a.network_budget, a.no_formal, a.offline = 12, False, True
    a.run = Path('runs') / NAME / str(time.time_ns())
    a.run.mkdir(parents=True, exist_ok=False)
    report = {'stage': NAME, 'status': 'BLOCKED', 'run_id': a.run.name, 'argv': sys.argv,
              'core_weight_updates': 0, 'interface_updates': 0, 'promotion': {'approved': False},
              'integrity_scope': 'pinned runtime inputs and frozen tensors',
              'gates': {'retention': None, 'regression_exam': None}}
    start = time.monotonic()
    print('Loading the frozen TRIL-Nexus core and candidate.', flush=True)
    try:
        if a.device == 'cuda':
            total = torch.cuda.get_device_properties(0).total_memory
            torch.cuda.set_per_process_memory_fraction(min(1.0, 2 * 1024**3 / total), 0)
        with (a.run / 'diagnostics.log').open('x', encoding='utf-8') as log:
            with redirect_stdout(log):
                x, historical, (_, _, baseline, vocab, semantic, parent_dir, evidence_report) = parent.load(a, report)
                model, vocab = previous.load_candidate(a.candidate, baseline, vocab, x.device)
            report['load_seconds'] = round(time.monotonic() - start, 2)
            report['candidate_sha256'] = old.b.sha(a.candidate)
            report['source_sha256'] = old.b.sha(Path(__file__))
            models = {**x.models, 'investigator': x.inv, 'premise': x.ver, 'evidence': x.ev,
                      'academy': semantic.model, 'historical_interface': baseline, 'candidate': model}
            before = {name: old.b.tensor_hash(module) for name, module in models.items()}

            def open_session():
                return Session(x, a, model, vocab, semantic, parent_dir, evidence_report)

            if a.retention:
                print('Replaying archived integrated retention.', flush=True)
                with redirect_stdout(log):
                    report['retention'] = legacy_validation.retention(x, a, historical)
                report['gates']['retention'] = report['retention']['passed']
            if a.exam:
                print('Running the 028R4 paired regression cases.', flush=True)
                with redirect_stdout(log):
                    report['regression'] = previous.exam(diagnostic.EXAM, open_session, a.run, time.monotonic() + 600)
                report['pairs'] = diagnostic.read_pairs(a.run / 'exam.jsonl')
                report['gates']['regression_exam'] = report['regression']['passed']
                for pair in report['pairs']:
                    print(f'{pair["id"]}: {pair["diagnosis"]}', flush=True)
                report['status'] = 'REGRESSION_RECORDED'
            else:
                session = open_session()
                try:
                    previous.console(session, log, time.monotonic() + 600)
                finally:
                    session.save(a.run)
                report['status'] = 'SESSION_COMPLETE'
            report['gates']['frozen_weights'] = before == {
                name: old.b.tensor_hash(module) for name, module in models.items()}
    except KeyboardInterrupt:
        report['status'] = 'INTERRUPTED'
    except Exception as exc:
        report.update(status='ERROR', error=str(exc), traceback=traceback.format_exc())
        print(f'Run stopped: {exc}', flush=True)
    finally:
        report['seconds'] = round(time.monotonic() - start, 2)
        old.b.write(a.run / 'summary.json', report)
        print(report['status'], a.run / 'summary.json', flush=True)
    return int(report['status'] not in ('REGRESSION_RECORDED', 'SESSION_COMPLETE')
               or any(value is False for value in report['gates'].values()))


if __name__ == '__main__':
    raise SystemExit(main())
