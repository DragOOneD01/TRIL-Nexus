"""NEXUS-076 E1. Run training explicitly with --train."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import random
import sys
import time
import traceback

import torch
from torch.nn import functional as F

import nexus076_curriculum as curriculum
import nexus076_e1 as e1
import nexus072_benchmark_compare as legacy
import nexus075_validate as historical

ROOT = e1.ROOT


@torch.no_grad()
def cache(context, rows):
    width = context.model.norm2.normalized_shape[0]
    hidden = torch.zeros(len(rows), e1.TOKENS, width)
    masks = torch.ones(len(rows), e1.TOKENS, dtype=torch.bool)
    for start in range(0, len(rows), 16):
        batch = rows[start:start+16]
        _, activations, pad = context.encode([row.text for row in batch])
        hidden[start:start+len(batch), :pad.shape[1]] = activations.cpu()
        masks[start:start+len(batch), :pad.shape[1]] = pad.cpu()
    return hidden, masks


def loss_for(outputs, labels, targets, vm_outcomes, pairs):
    owner, item, count, kind, geometry = outputs
    positive = labels[:, 3].bool()
    lexical = F.cross_entropy(kind, labels[:, 3])
    if not positive.any():
        return lexical
    expected = labels[positive, 2]
    lexical = lexical + sum(F.cross_entropy(out[positive], labels[positive, i])
                            for i, out in enumerate((owner, item, count)))
    logp = count[positive].log_softmax(-1)
    # Marginal probability of candidates that produce the expected native outcome.
    support = vm_outcomes[None, :, :] == vm_outcomes[expected, None, :]
    consequence = -torch.logsumexp(logp[..., None].masked_fill(~support, -torch.inf), dim=1).mean()
    geometry_loss = (1 - F.cosine_similarity(geometry[positive], targets[positive])).mean()
    probabilities = count.softmax(-1)
    invariance = torch.stack([(probabilities[a]-probabilities[b]).square().sum() for a,b in pairs]).mean() if pairs else 0
    return lexical + 0.6*consequence + 0.25*geometry_loss + invariance


def evaluate(model, context, core, cases, execute=True):
    model.eval()
    rows = []
    grouped = defaultdict(list)
    for start in range(0, len(cases), 16):
        batch = cases[start:start+16]
        hypotheses = e1.infer(model, context, core.rt.r6, [case.text for case in batch])
        for case, hypothesis in zip(batch, hypotheses):
            correct = case.binding == hypothesis
            if case.binding is not None:
                grouped[case.group].append(correct)
            row = dict(text=case.text, family=case.family, expected=case.binding, actual=hypothesis, binding_correct=correct)
            if execute:
                intervention = None if case.binding is None else (*case.binding[:2], 3)
                actual = e1.cognitively_execute(core, case.text, hypothesis, intervention, seed=761+len(rows))
                expected = None
                if case.binding is not None:
                    entity, item, count = case.binding
                    expected = {f'{entity}|{item}|{item}': e1.sem.vm(core.rt, f'{count}+3')}
                row.update(execution=actual, expected_inventory=expected, cognitive_correct=actual['inventory']==expected,
                           end_to_end=correct and actual['inventory']==expected)
            rows.append(row)
    positive = [row for row in rows if row['expected'] is not None]
    negative = [row for row in rows if row['expected'] is None]
    def rate(items, key):
        return sum(row[key] for row in items)/len(items) if items else None
    groups = [items for items in grouped.values() if len(items)>1]
    return dict(total=len(rows), positive=len(positive), negative=len(negative),
                exact=rate(positive,'binding_correct'), rejection=rate(negative,'binding_correct'),
                equivalence=sum(all(items) for items in groups)/len(groups) if groups else None,
                end_to_end=rate(positive,'end_to_end') if execute else None,
                families={name:dict(total=len(items), exact=rate(items,'binding_correct'),
                                    end_to_end=rate(items,'end_to_end') if execute else None)
                          for name in sorted({row['family'] for row in rows})
                          for items in [[row for row in rows if row['family']==name]]},
                rows=rows)


def train(model, context, core, updates, report):
    study = curriculum.split('train', 240, 76101)
    dev = curriculum.split('dev', 35, 76102)
    geometry = e1.rectangles(core.rt)
    if core.rt.d.type == 'cuda':
        torch.cuda.reset_peak_memory_stats(core.rt.d)
    vm_outcomes = torch.tensor(e1.cognitive_table(core.rt), device=core.rt.d)
    hidden, pad = cache(context, study)
    labels = torch.tensor([curriculum.labels(case) for case in study])
    targets = torch.stack([geometry[(e1.fingerprint(case.binding[0],0), e1.fingerprint(case.binding[1],8))]
                           if case.binding else torch.zeros_like(next(iter(geometry.values()))) for case in study]).cpu()
    groups = defaultdict(list)
    for i, case in enumerate(study):
        groups[case.group].append(i)
    rng = random.Random(76103)
    opt = torch.optim.AdamW(model.parameters(), lr=5e-4)
    best = None
    selected_score = (-1., -1.)
    replay = []
    report['study_count'] = len(study)
    report['dev_count'] = len(dev)
    report['history'] = []
    start = time.monotonic()
    for step in range(1, updates+1):
        ordered = list(groups)
        group_pool = ordered[:80] if step <= updates//4 else ordered
        a, b = rng.sample(group_pool, 2)
        c = rng.choice(replay or group_pool)
        indices = [i for group in (a,b,c) for i in groups[group]]
        pairs = [(i,j) for i, index in enumerate(indices) for j in range(i+1,len(indices))
                 if index != indices[j] and study[index].binding is not None and
                 study[index].binding == study[indices[j]].binding]
        model.train()
        output = model(hidden[indices].to(core.rt.d), pad[indices].to(core.rt.d), core.rt.r6)
        loss = loss_for(output, labels[indices].to(core.rt.d), targets[indices].to(core.rt.d), vm_outcomes, pairs)
        if not torch.isfinite(loss):
            raise FloatingPointError('Nonfinite E1 loss')
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
        opt.step()
        if c not in replay:
            replay.append(c)
        for group in (a,b):
            if group not in replay:
                replay.append(group)
        time_limit = time.monotonic()-start >= 1200
        if step == 1 or step % 100 == 0 or step == updates or time_limit:
            metrics = evaluate(model, context, core, dev, execute=True)
            metrics.pop('rows')
            report['history'].append(dict(step=step, loss=float(loss.detach()), **metrics))
            print(report['history'][-1], flush=True)
            score = (min(metrics['end_to_end'], metrics['rejection'], metrics['equivalence']), metrics['end_to_end'])
            if score > selected_score:
                best = {k: v.detach().cpu().clone() for k,v in model.state_dict().items()}
                selected_score = score
                report['selected_step'] = step
        if time_limit:
            break
    report['updates'] = step
    model.load_state_dict(best, strict=True)


def retention(core):
    result = {}
    for pid, prompt, targets in legacy.PROBES:
        turn = core.handle_turn(prompt, scope=f'076-retention-{pid}')
        answer = turn['objectives'][0]['answer']
        if pid.startswith('P4'):
            correct = (answer or {}).get('final_values') == {'Alice': 9, 'Bob': 11}
        else:
            correct = legacy._check_hit(str(answer), targets, pid)
        result[pid] = turn['overall_status']=='VERIFIED_RESOLVED' and correct
    math = core.handle_turn('What is (7 + 5) * 3?', scope='076-retention-math')
    result['VM'] = (math['objectives'][0]['answer'] or {}).get('answer')==36
    result['019R1'] = core.handle_turn('/cartography', scope='076-retention-geometry')['overall_status']=='VERIFIED_RESOLVED'
    result['015IR3_memory'] = historical._test_015ir3_core_memory()['pass']
    return result


def independent(path):
    rows = []
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if not line.strip():
            continue
        data = json.loads(line)
        binding = data['binding']
        if binding is not None:
            owner, item, quantity = binding
            if not (owner.isalpha() and item.isalpha() and type(quantity) is int and 0<=quantity<=e1.LIMIT):
                raise ValueError('Exam binding must contain a single-word entity, item and quantity 0–64')
            binding = (owner.casefold(), item.casefold(), quantity)
        rows.append(curriculum.Example(data['text'], binding, int(data['group']), str(data['family'])))
    if not rows:
        raise ValueError('Independent exam is empty')
    seen = {tuple(token.casefold() for token in e1.sem.words(case.text))
            for split, groups, seed in [('train',240,76101),('dev',35,76102),('exam',36,76104)]
            for case in curriculum.split(split, groups, seed)}
    for row in rows:
        key = tuple(token.casefold() for token in e1.sem.words(row.text))
        if key in seen:
            raise ValueError('Independent exam contains a repeated prompt')
        seen.add(key)
    grouped = defaultdict(list)
    for row in rows:
        if row.binding is not None:
            grouped[row.group].append(row.binding)
    if not any(len(group)>1 for group in grouped.values()) or not any(row.binding is None for row in rows):
        raise ValueError('Exam needs a paraphrase group and a non-ownership case')
    if any(len(set(group)) != 1 for group in grouped.values()):
        raise ValueError('A paraphrase group must have one shared binding')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--train', action='store_true')
    mode.add_argument('--candidate', type=Path)
    mode.add_argument('--preflight', action='store_true')
    parser.add_argument('--device', choices=('cuda','cpu'), default='cuda')
    parser.add_argument('--updates', type=int, default=600)
    parser.add_argument('--exam-file', type=Path)
    parser.add_argument('--chat', action='store_true')
    args = parser.parse_args()
    if not 1<=args.updates<=800 or (args.chat and not args.candidate) or (args.exam_file and not args.candidate):
        parser.error('Use 1–800 updates. Chat and independent exams require a saved candidate.')
    run = ROOT/'runs/NEXUS-076-ENGLISH-E1'/str(time.time_ns())
    run.mkdir(parents=True, exist_ok=False)
    report = dict(version='NEXUS-076-E1', command=sys.argv, status='INCOMPLETE', promoted=False,
                  parents=['015IR3/1797421359369708400','021R1/1797440035396950500','075R3/1797693272612126400'])
    start = time.perf_counter()
    try:
        protected = [e1.ACADEMY, *ROOT.glob('nexus075r3*.py'), *ROOT.glob('nexus076*.py'),
                     ROOT/'runs/NEXUS-075R3-TRUNK/1797693272612126400/summary.json']
        report['input_hashes'] = {str(path):e1.file_hash(path) for path in protected}
        core = e1.trunk.Nexus075R3Core(device=args.device)
        if core.device_str != args.device:
            raise RuntimeError(f'Requested device unavailable: {args.device}')
        context = e1.Context(core.rt.d)
        width = context.model.norm2.normalized_shape[0]
        model = e1.Binding(width, core.rt.r6).to(core.rt.d)
        report['trainable_parameters'] = sum(p.numel() for p in model.parameters())
        report['academy_initial'] = e1.trunk.parent.base021.modelhash(context.model)
        if args.preflight:
            report['interface'] = e1.infer(model, context, core.rt.r6, ['Alice has twelve books.'])
            report['typed_execution'] = e1.cognitively_execute(core,'typed input',('alice','books',12),('alice','books',3))
            if report['typed_execution']['inventory'] != {'alice|books|books':15}:
                raise RuntimeError('Native inventory contracts failed')
            with torch.no_grad():
                study = curriculum.split('train', 2, 76101)
                hidden, masks = cache(context, study)
                output = model(hidden.to(core.rt.d), masks.to(core.rt.d), core.rt.r6)
                table = torch.tensor(e1.cognitive_table(core.rt), device=core.rt.d)
                geometry = e1.rectangles(core.rt)
                label = torch.tensor([curriculum.labels(case) for case in study], device=core.rt.d)
                targets = torch.stack([geometry[(e1.fingerprint(case.binding[0],0), e1.fingerprint(case.binding[1],8))]
                    if case.binding else torch.zeros_like(next(iter(geometry.values()))) for case in study])
                loss = loss_for(output, label, targets, table, [(0,1)])
                if not torch.isfinite(loss):
                    raise FloatingPointError('Nonfinite preflight loss')
                report['vm_table_shape'] = list(table.shape)
                report['forward_loss'] = float(loss)
            report['status'] = 'SMOKE_ONLY'
        else:
            if args.train:
                train(model,context,core,args.updates,report)
                candidate = run/'e1.pt'
                with candidate.open('xb') as fp:
                    torch.save(dict(version='NEXUS-076-E1', model=model.state_dict()),fp)
            else:
                candidate = args.candidate
                payload = torch.load(candidate,map_location=core.rt.d,weights_only=True)
                if payload['version']!='NEXUS-076-E1':
                    raise ValueError('Wrong candidate version')
                model.load_state_dict(payload['model'],strict=True)
            report['candidate'] = str(candidate.resolve())
            report['candidate_sha256'] = e1.file_hash(candidate)
            if args.chat:
                for line in iter(lambda:input('English > ').strip(), 'quit'):
                    if line:
                        hypothesis = e1.infer(model,context,core.rt.r6,[line])[0]
                        out = e1.cognitively_execute(core,line,hypothesis)
                        inventory = out['inventory']
                        if not inventory:
                            print('I could not ground this inventory statement.')
                        else:
                            for key,value in inventory.items():
                                entity, item, _ = key.split('|')
                                print(f'I understood that {entity} has {value} {item}.')
                report['status']='CHAT_ONLY'
            else:
                cases = independent(args.exam_file) if args.exam_file else curriculum.split('exam',36,76104)
                metrics = evaluate(model,context,core,cases)
                report['independent'] = bool(args.exam_file)
                report['metrics'] = metrics
                report['retention'] = retention(core)
                report['gates'] = dict(equivalence=(metrics['equivalence'] or 0)>=.9,
                    consequences=(metrics['end_to_end'] or 0)>=.9, rejection=(metrics['rejection'] or 0)>=.9,
                    families=all(m['end_to_end']>=.9 for m in metrics['families'].values()),
                    retention=all(ok for name,ok in report['retention'].items() if name!='P6_periodic_conditional'))
                report['status']='BOUNDED_PASS' if all(report['gates'].values()) else 'PARTIAL'
        core.rt.finish()
        report['native_runtime']=core.rt_report
        report['integrity'] = (
            all(e1.file_hash(Path(path))==value for path,value in report['input_hashes'].items())
            and all(core.rt_report['weights_unchanged'].values())
            and e1.trunk.parent.base021.modelhash(context.model)==report['academy_initial']
            and ('candidate' not in report or e1.file_hash(Path(report['candidate']))==report['candidate_sha256'])
        )
        if not report['integrity']:
            report['status']='INTEGRITY_FAILURE'
    except (EOFError,KeyboardInterrupt):
        report['status']='INTERRUPTED'
    except Exception:
        report['status']='BLOCKED'
        report['error']=traceback.format_exc()
        print(report['error'])
    finally:
        report.update(seconds=time.perf_counter()-start,peak_cuda_bytes=torch.cuda.max_memory_allocated())
        with (run/'summary.json').open('x',encoding='utf-8') as fp:
            json.dump(report,fp,indent=2,ensure_ascii=False)
        print(run,report['status'])
    return int(report['status'] not in ('SMOKE_ONLY','CHAT_ONLY','BOUNDED_PASS'))


if __name__ == '__main__':
    raise SystemExit(main())

