"""NEXUS-076R1 ordered E1 diagnosis and checkpoint-selection control."""
import argparse
from collections import Counter, defaultdict
from dataclasses import replace
import json
from pathlib import Path
import random
import sys
import time
import traceback
from zipfile import ZipFile, ZIP_DEFLATED

import torch
from torch.nn import functional as F

import nexus076 as baseline
import nexus076_curriculum as curriculum
import nexus076_e1 as e1

ROOT = e1.ROOT
PARENT = ROOT / 'runs/NEXUS-076-ENGLISH-E1/1797693895415101000'
STUDY = (240, 76101)
DEV = (35, 76102)
EXAM = (36, 76104)


def cohort(study):
    """Matched generated probes. Originals are a deterministic study subset."""
    examples = []
    observed = {tuple(e1.sem.words(row.text.casefold())) for row in study}
    held_names = curriculum.LEXICON['exam'][0].lower().split()
    held_items = curriculum.LEXICON['exam'][1].split()
    for row in study:
        if row.binding is not None and row.family == 'owns':
            examples.append(row)
        if len(examples) == 64:
            break
    partitions = defaultdict(list)
    for i, row in enumerate(examples):
        name, item, amount = row.binding
        for family, template in curriculum.EXAM.items():
            text = template.format(name=name, item=item, quantity=curriculum.number(amount, 0))
            if tuple(e1.sem.words(text.casefold())) in observed:
                raise RuntimeError('Study/exam text overlap')
            partitions['studied_fact_new_form'].append(replace(row, text=text, family=family))
        for axis, novel_name, novel_item in [
                ('matched_studied', name, item),
                ('new_owner', held_names[i % len(held_names)], item),
                ('new_item', name, held_items[i % len(held_items)]),
                ('new_owner_and_item', held_names[i % len(held_names)], held_items[i % len(held_items)])]:
            text = row.text.replace(item, novel_item)
            if novel_name != name:
                words = e1.sem.words(text)
                words[0] = novel_name.upper() if words[0].isupper() else (
                    novel_name.capitalize() if words[0].istitle() else novel_name)
                text = ' '.join(words)
            partitions[axis].append(replace(row, text=text, binding=(novel_name, novel_item, amount)))
    return partitions


def bucket_report(cohorts):
    result = {}
    for axis, role in enumerate(('owner', 'item')):
        values = sorted({row.binding[axis] for cohort in cohorts for row in cohort if row.binding})
        buckets = defaultdict(list)
        for value in values:
            buckets[e1.fingerprint(value, axis * 8)].append(value)
        result[role] = dict(values=len(values), buckets=buckets,
                            collision_pairs=sum(len(items)*(len(items)-1)//2 for items in buckets.values()))
    return result


@torch.no_grad()
def measure(model, context, core, cases):
    model.eval()
    counters = defaultdict(Counter)
    entropy = defaultdict(float)
    confidence = defaultdict(float)
    activations = []
    bindings = []
    all_pairs = []
    rows = []
    start = time.perf_counter()
    for idx in range(0, len(cases), 32):
        batch = cases[idx:idx+32]
        tokens, context_values, mask = context.encode([case.text for case in batch])
        output = model(context_values, mask, core.rt.r6)
        probabilities = [value.softmax(-1).cpu() for value in output[:4]]
        activations.append(F.normalize(output[4], dim=-1).cpu())
        for i, (case, words) in enumerate(zip(batch, tokens)):
            predicted = [int(p[i].argmax()) for p in probabilities]
            owner, item, amount, kind = predicted
            prediction = None
            if kind and owner != item and words[owner].isalpha() and words[item].isalpha():
                prediction = (words[owner].casefold(), words[item].casefold(), amount)
            expected = curriculum.labels(case)
            rows.append(dict(text=case.text, actual=prediction, expected=case.binding, family=case.family,
                             predicts_ownership=bool(kind)))
            for family in ('all', case.family):
                stat = counters[family]
                stat['total'] += 1
                stat['exact'] += prediction == case.binding
                stat['strict_exact'] += prediction == case.binding if case.binding is not None else kind == 0
                stat['ownership'] += kind == expected[3]
                if case.binding is not None:
                    stat['positive'] += 1
                    stat['positive_exact'] += prediction == case.binding
                    for j, field in enumerate(('owner','item','quantity')):
                        stat[field] += predicted[j] == expected[j]
                else:
                    stat['negative'] += 1
                    stat['rejected'] += kind == 0
            bindings.append(case.binding)
            for field, probability in zip(('owner','item','quantity','ownership'), probabilities):
                p = probability[i]
                entropy[field] += float(-(p * p.clamp_min(1e-30).log()).sum())
                confidence[field] += float(p.max())
    groups = defaultdict(list)
    for case, row in zip(cases, rows):
        if case.binding:
            groups[case.group].append(row['expected']==row['actual'])
    group_results = [all(group) for group in groups.values() if len(group)>1]
    matrix = torch.cat(activations)
    eig = torch.linalg.eigvalsh(matrix.T @ matrix if len(matrix)>matrix.shape[1] else matrix @ matrix.T).clamp_min(0)
    mass = eig / eig.sum().clamp_min(1e-8)
    rank = float((-(mass*mass.clamp_min(1e-30).log()).sum()).exp())
    similarity = defaultdict(list)
    for i in range(len(bindings)):
        a = bindings[i]
        if a is None:
            continue
        for j in range(i+1, min(i+65,len(bindings))):
            b = bindings[j]
            if b is None:
                continue
            if a == b:
                group = 'same_binding'
            elif a[2] == b[2]:
                same_bucket = all(e1.fingerprint(a[k],8*k)==e1.fingerprint(b[k],8*k) for k in (0,1))
                group = 'distinct_binding_same_bucket' if same_bucket else 'distinct_binding_other_bucket'
            else:
                continue
            all_pairs.append((i,j,group))
    if all_pairs:
        i,j = (torch.tensor(indices) for indices in zip(*[pair[:2] for pair in all_pairs]))
        cosines = (matrix[i] * matrix[j]).sum(-1)
        for (_,_,group), score in zip(all_pairs, cosines.tolist()):
            similarity[group].append(score)
    return dict(counts=counters, equivalence=dict(correct=sum(group_results),total=len(group_results)),
                entropy={k:v/len(cases) for k,v in entropy.items()},
                mean_confidence={k:v/len(cases) for k,v in confidence.items()},
                effective_rank=rank, predicted_distribution=Counter(str(row['actual']) for row in rows),
                cosine={key:dict(total=len(values),mean=sum(values)/len(values)) for key,values in similarity.items()},
                seconds=time.perf_counter()-start, predictions=rows)


def loss_components(output, labels, targets, native_table, pairs):
    owner, item, count, kind, geometry = output
    positive = labels[:,3].bool()
    expected = labels[positive,2]
    components = {'ownership':F.cross_entropy(kind,labels[:,3])}
    for i, (key, logits) in enumerate(zip(('owner','item','quantity'),(owner,item,count))):
        components[key] = F.cross_entropy(logits[positive],labels[positive,i])
    logp = count[positive].log_softmax(-1)
    support = native_table[None,:,:] == native_table[expected,None,:]
    outcome = -torch.logsumexp(logp[...,None].masked_fill(~support,-torch.inf),dim=1).mean(0)
    components.update(native_add=outcome[0],native_modulo=outcome[1],
                      geometry=(1-F.cosine_similarity(geometry[positive],targets[positive])).mean())
    distribution = count.softmax(-1)
    components['invariance'] = (torch.stack([(distribution[i]-distribution[j]).square().sum()
                                              for i,j in pairs]).mean() if pairs else count.sum()*0)
    return components


def gradient_probe(model, inputs, labels, targets, table, pairs, native):
    outputs = model(*inputs,native)
    parts = loss_components(outputs, labels, targets, table, pairs)
    parameters = dict(model.named_parameters())
    gradients = {}
    for name,value in parts.items():
        derivatives = torch.autograd.grad(value,tuple(parameters.values()),retain_graph=True,allow_unused=True)
        gradients[name] = {key:float(grad.norm()) if grad is not None else 0.
                           for key,grad in zip(parameters,derivatives)}
    original = baseline.loss_for(outputs,labels,targets,table,pairs)
    rebuilt = sum(parts[k] for k in ('owner','item','quantity','ownership','invariance'))
    rebuilt = rebuilt + .3*(parts['native_add']+parts['native_modulo']) + .25*parts['geometry']
    torch.testing.assert_close(original,rebuilt)
    torch.testing.assert_close(parts['native_add'],parts['quantity'])
    return dict(loss={k:float(v.detach()) for k,v in parts.items()}, gradient_l2=gradients,
                original_total=float(original.detach()), native_add_equals_quantity=True)


def snapshot(model):
    return {key:value.detach().cpu().clone() for key,value in model.state_dict().items()}


def diagnostic_data(core, context, cases):
    geometry = e1.rectangles(core.rt)
    table = torch.tensor(e1.cognitive_table(core.rt),device=core.rt.d)
    h, pad = baseline.cache(context,cases)
    labels = torch.tensor([curriculum.labels(case) for case in cases])
    targets = torch.stack([geometry[(e1.fingerprint(case.binding[0],0), e1.fingerprint(case.binding[1],8))]
                           if case.binding else torch.zeros_like(next(iter(geometry.values()))) for case in cases]).cpu()
    return h,pad,labels,targets,table


def batch_from(cases,data,indices,device):
    hidden,pad,labels,targets,table = data
    pairs = [(i,j) for i,a in enumerate(indices) for j in range(i+1,len(indices))
             if a != indices[j] and cases[a].binding and cases[a].binding==cases[indices[j]].binding]
    return (hidden[indices].to(device),pad[indices].to(device)),labels[indices].to(device),targets[indices].to(device),table,pairs


def train_control(model,context,core,study,dev,updates,overfit,report,run):
    groups = defaultdict(list)
    for i,case in enumerate(study):
        groups[case.group].append(i)
    order = list(groups)
    fixed = [i for group in order[:2] for i in groups[group]]
    data = diagnostic_data(core,context,study)
    rng = random.Random(76103)
    opt = torch.optim.AdamW(model.parameters(),lr=5e-4)
    selected = {}
    replay = []
    start = time.monotonic()
    report['curve'] = []
    for step in range(1,updates+1):
        pool = order[:80] if step<=updates//4 else order
        a,b = rng.sample(pool,2)
        c = rng.choice(replay or pool)
        for group in (c,a,b):
            if group not in replay:
                replay.append(group)
        indices = fixed if overfit else [i for group in (a,b,c) for i in groups[group]]
        inputs,labels,targets,table,pairs = batch_from(study,data,indices,core.rt.d)
        opt.zero_grad(set_to_none=True)
        model.train()
        loss = baseline.loss_for(model(*inputs,core.rt.r6),labels,targets,table,pairs)
        if not torch.isfinite(loss):
            raise RuntimeError('Nonfinite original E1 objective')
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
        opt.step()
        expired = time.monotonic()-start>=1200
        if step==1 or step%(10 if overfit else 100)==0 or step==updates or expired:
            row = dict(step=step, batch_loss=float(loss.detach()),
                       components=gradient_probe(model,inputs,labels,targets,table,pairs,core.rt.r6))
            if overfit:
                row['subset'] = measure(model,context,core,[study[i] for i in fixed])['counts']
            else:
                metrics = baseline.evaluate(model,context,core,dev)
                metrics.pop('rows')
                row['dev'] = metrics
                positive,rejection,equiv = (metrics[name] for name in ('end_to_end','rejection','equivalence'))
                components = measure(model,context,core,dev)['counts']['all']
                explicit_rejection = components['rejected']/components['negative']
                row['dev_explicit_rejection'] = explicit_rejection
                # Compare selectors over the same snapshots. The corrected primary
                # score responds to all three terms even when one has zero successes.
                scores = {'original':(min(positive,rejection,equiv),positive),
                          'balanced':((positive+explicit_rejection+equiv)/3,explicit_rejection,positive)}
                for key,score in scores.items():
                    if key not in selected or score > selected[key][0]:
                        selected[key] = (score,step,snapshot(model))
            report['curve'].append(row)
            print(f'Update {step}, loss {row["batch_loss"]:.4f}',flush=True)
        if expired:
            break
    report['updates'] = step
    if overfit:
        return
    report['selector_comparison'] = {}
    frozen = {}
    for key,(_,step,weights) in selected.items():
        path = run/f'{key}.pt'
        with path.open('xb') as fp:
            torch.save(dict(version='NEXUS-076-E1',model=weights),fp)
        frozen[key] = (path, step, e1.file_hash(path))
    for key,(path,step,digest) in frozen.items():
        # Both selectors are finalized before evaluating either on the exam.
        model.load_state_dict(torch.load(path,weights_only=True,map_location=core.rt.d)['model'])
        exam = curriculum.split('exam',*EXAM)
        report['selector_comparison'][key] = dict(step=step, sha256=digest,
            exam=baseline.evaluate(model,context,core,exam), strict_exam=measure(model,context,core,exam))
        if e1.file_hash(path)!=digest:
            raise RuntimeError('Selected checkpoint changed during exam')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    cli.add_argument('--mode',choices=('diagnose','overfit','selection','all','exam'),default='diagnose')
    cli.add_argument('--candidate',type=Path,default=PARENT/'e1.pt')
    cli.add_argument('--exam-file',type=Path)
    cli.add_argument('--updates',type=int,default=600)
    args = cli.parse_args()
    if not 1<=args.updates<=600 or (args.mode=='exam')!=bool(args.exam_file):
        cli.error('Use 1–600 updates and supply --exam-file for exam mode only.')
    run = ROOT/'runs/NEXUS-076R1-DIAGNOSIS'/str(time.time_ns())
    run.mkdir(parents=True,exist_ok=False)
    report = dict(version='NEXUS-076R1',mode=args.mode,status='INCOMPLETE',promoted=False,
                  command=sys.argv,updates=0)
    start = time.perf_counter()
    try:
        candidate = args.candidate.resolve()
        paths = [candidate, e1.ACADEMY, PARENT/'summary.json', *ROOT.glob('nexus076*.py')]
        for name in ('005r6','005r7','007','008','009','010','015c','015g','015h','015ir3','019r1','021r1',
                     '021','071r4r3_growth_grounder','075r3_core','075r3_semantics','075r3_verify'):
            paths.append(ROOT/f'nexus{name}.py')
        report['input_hashes'] = {str(path):e1.file_hash(path) for path in paths}
        core = e1.trunk.Nexus075R3Core(device=args.device)
        if core.device_str!=args.device:
            raise RuntimeError(f'Requested device unavailable: {args.device}')
        context = e1.Context(core.rt.d)
        model = e1.Binding(context.model.norm2.normalized_shape[0],core.rt.r6).to(core.rt.d)
        initial = snapshot(model)
        academy_hash = e1.trunk.parent.base021.modelhash(context.model)
        history = json.loads((PARENT/'summary.json').read_text(encoding='utf-8'))
        report['original_dev_history'] = history['history']
        report['original_selected_step'] = history['selected_step']
        report['selector_primary_zero_every_step'] = all(min(row['equivalence'],row['end_to_end'],row['rejection'])==0
                                                         for row in history['history'])
        if candidate==PARENT/'e1.pt' and report['input_hashes'][str(candidate)]!=history['candidate_sha256']:
            raise RuntimeError('Historical E1 checkpoint hash mismatch')
        payload = torch.load(candidate,map_location=core.rt.d,weights_only=True)
        if payload['version']!='NEXUS-076-E1':
            raise ValueError('Expected an E1 checkpoint')
        model.load_state_dict(payload['model'],strict=True)
        study = curriculum.split('train',*STUDY)
        dev = curriculum.split('dev',*DEV)
        exam = curriculum.split('exam',*EXAM)
        if args.mode=='exam':
            report['independent_sha256'] = e1.file_hash(args.exam_file)
            report['independent'] = baseline.evaluate(model,context,core,baseline.independent(args.exam_file))
        if args.mode in ('diagnose','all'):
            cohorts = dict(study=study,dev=dev,exam=exam,**cohort(study))
            report['buckets'] = bucket_report([study,dev,exam])
            report['diagnostics'] = {}
            for name,cases in cohorts.items():
                measured = measure(model,context,core,cases)
                report['diagnostics'][name] = measured
                print(name, dict(measured['counts']['all']),flush=True)
            probe = study[:12]
            data = diagnostic_data(core,context,probe)
            report['gradient_probe'] = gradient_probe(model,*batch_from(probe,data,list(range(len(probe))),core.rt.d),core.rt.r6)
            report['reproduced_native_exam'] = baseline.evaluate(model,context,core,exam)
        report['retention_before'] = baseline.retention(core)
        if args.mode in ('overfit','all'):
            model.load_state_dict(initial)
            report['overfit'] = {}
            train_control(model,context,core,study,dev,min(80,args.updates),True,report['overfit'],run)
            report['updates'] += report['overfit']['updates']
        if args.mode in ('selection','all'):
            model.load_state_dict(initial)
            report['selection'] = {}
            train_control(model,context,core,study,dev,args.updates,False,report['selection'],run)
            report['updates'] += report['selection']['updates']
        report['retention_after'] = baseline.retention(core) if report['updates'] else report['retention_before']
        report['no_regression_on_probes'] = all(not ok or report['retention_after'][name]
                                                for name,ok in report['retention_before'].items())
        core.rt.finish()
        report['runtime'] = core.rt_report
        report['native_integrity'] = (all(core.rt_report['weights_unchanged'].values())
            and all(e1.file_hash(Path(path))==value for path,value in report['input_hashes'].items())
            and academy_hash==e1.trunk.parent.base021.modelhash(context.model))
        report['parameters'] = sum(parameter.numel() for parameter in model.parameters())
        report['status'] = 'PARTIAL' if report['native_integrity'] else 'INTEGRITY_FAILURE'
    except Exception:
        report['status']='BLOCKED'
        report['error']=traceback.format_exc()
        print(report['error'])
    finally:
        report.update(seconds=time.perf_counter()-start,peak_cuda_bytes=torch.cuda.max_memory_allocated())
        summary = run/'summary.json'
        with summary.open('x',encoding='utf8') as fp:
            json.dump(report,fp,indent=2,ensure_ascii=False)
        with ZipFile(run/'report.zip','x',ZIP_DEFLATED) as archive:
            for path in (summary, Path(__file__), ROOT/'NEXUS-076R1-AUDIT.md'):
                archive.write(path,path.name)
        print(run,report['status'])
    return 0 if report['status']=='PARTIAL' else 1


if __name__=='__main__':
    raise SystemExit(main())

