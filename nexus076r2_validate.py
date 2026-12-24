"""R2-A/B paired frozen-state experiment. No optimizer or training entry point."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace
from zipfile import ZipFile, ZIP_DEFLATED

import torch

import nexus012r6
import nexus015ir3
import nexus021r1
import nexus076 as parent
import nexus076_curriculum as curriculum
import nexus076r2 as revision
from nexus076_e1 import ROOT, ACADEMY, Binding, Context, file_hash, trunk

RUNS = ROOT/'runs'
PARENT = RUNS/'NEXUS-076-ENGLISH-E1/1797693895415101000'


def built_in():
    """Simulated inventory worlds. Generate public channels before grader keys."""
    worlds = [
        ('Ada','coins',12,'owns','complete'),('Mira','shells',12,'has','complete'),
        ('Rohan','pens',11,'owner','complete'),('Leona','keys',12,'belong','complete'),
        ('Finn','beads',24,'has','complete'),('Tessa','cups',12,'retains','complete'),
        ('Pavel','plates',17,'count','complete'),('Tariq','gems',31,'legal','complete'),
        ('Priya','maps',8,'possesses','complete'),('Jem','stamps',23,'attributed','complete'),
        ('Dina','bolts',0,'non_ownership','complete'),('Niko','books',0,'non_ownership','complete'),
        ('Mira','shells',12,'has','absent'),('Omar','stamps',20,'legal','conflict'),
        ('Vera','books',19,'count','e1_failure'),
    ]
    for i,(owner,item,quantity,family,condition) in enumerate(worlds):
        owns = family!='non_ownership'
        if owns:
            template = (curriculum.TRAIN|curriculum.EXAM)[family]
            text = template.format(name=owner,item=item,quantity=curriculum.number(quantity,i%3))
        else:
            text = f'{owner} hopes to acquire some {item}.'
        if condition=='e1_failure':
            text = 'In the presence of the auditor and the attending staff the signed register was opened and read from cover to cover for everyone who had gathered that afternoon while the owners and the custodians waited outside the room in the adjoining hallway. '+text
        observations = [revision.Observation('ownership',int(owns),f'ownership-register/{i}')]
        if owns:
            observations.extend((
                revision.Observation('owner',owner.lower(),f'account-register/{i}'),
                revision.Observation('item',item,f'stock-catalogue/{i}'),
                revision.Observation('quantity',quantity,f'physical-count/{i}'),
            ))
        if condition=='absent':
            observations = [o for o in observations if o.field!='quantity']
        elif condition=='conflict':
            observations.append(revision.Observation('quantity',(quantity+1)%65,f'other-context/{i}'))
        wanted = (owner.lower(),item,quantity,1) if owns else ('non_ownership',)
        yield dict(id=f'076r2-{i}',text=text,observations=observations,expected=wanted,
                   family=family,condition=condition)


def external(path):
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if line.strip():
            row = json.loads(line)
            yield dict(id=str(row['id']),text=row['text'],family=row.get('family','external'),
                       observations=[revision.Observation(**o) for o in row.get('observations',[])],
                       expected=tuple(row['expected']) if row.get('expected') is not None else None,
                       condition=row.get('condition','external'))


def experiment(core, model, context, cases, report):
    if not cases or len({c['id'] for c in cases})!=len(cases):
        raise ValueError('Episode identifiers must be unique')
    memory = revision.WitnessMemory(core.rt)
    loop = revision.Revision(core,memory)
    results = report['episodes']
    for case in cases:
        for record in case['observations']:
            memory.add(case['id'],record)
        p = revision.propose(model,context,core.rt.r6,[case['text']])[0]
        if case['expected']==('non_ownership',):
            initial = ('non_ownership',) if p.initial and p.initial[-1]==0 else p.initial
            available = any(candidate[-1]==0 for candidate in p.alternatives)
        else:
            initial = p.initial
            available = case['expected'] in p.alternatives
        insufficient = case['condition'] in ('absent','conflict') or case['expected'] is None
        category = 'insufficient' if insufficient else 'initially_available' if available else 'requires_construction'
        expected = None if insufficient else case['expected']
        arms = {}
        # Identical requests, observations and proposals within each paired comparison.
        for name, feedback, recall, perturb in [('off',False,True,False),('on',True,True,False),
                   ('no_memory',True,False,False),('perturbed_off',False,True,True),('perturbed_on',True,True,True)]:
            if insufficient and perturb:
                continue
            start = time.perf_counter()
            result = loop.run(case['id'],case['text'],p,feedback=feedback,recall=recall,perturb=perturb)
            final = result['final']
            arms[name] = dict(result, correct=final==expected,
                recovered=expected is not None and initial!=expected and final==expected,
                degraded=expected is not None and initial==expected and final!=expected,
                seconds=time.perf_counter()-start)
        results.append(dict(id=case['id'], family=case['family'], condition=case['condition'],
                            category=category, expected=expected, initial_correct=expected is not None and initial==expected,
                            arms=arms))
        print(case['id'],category,'feedback',arms['on']['final'],'control',arms['off']['final'],flush=True)
    counts = defaultdict(dict)
    influence = Counter()
    for episode in results:
        for name, arm in episode['arms'].items():
            for group in ('all',episode['category'],'family:'+episode['family']):
                counter = counts[group].setdefault(name,Counter())
                counter.update(total=1,correct=int(arm['correct']),recovered=int(arm['recovered']),
                               degraded=int(arm['degraded']),initial_correct=int(episode['initial_correct']),
                               eligible_recovery=int(not episode['initial_correct'] and episode['expected'] is not None),
                               abstained=int(arm['final'] is None),
                               unsafe=int(episode['expected'] is None and arm['final'] is not None))
        for a,b,key in [('off','on','natural'),('perturbed_off','perturbed_on','controlled')]:
            if b not in episode['arms']:
                continue
            control, treated = (episode['arms'][name] for name in (a,b))
            left,right = [next((ev['routes'] for ev in arm['steps'] if 'routes' in ev),{})
                          for arm in (control,treated)]
            for f in left.keys() & right.keys():
                x,y = left[f],right[f]
                if 'output_logits' not in x or 'output_logits' not in y:
                    continue
                influence[key+'_comparable_routes'] += 1
                influence[key+'_different_neural_input'] += x['embedding_hash']!=y['embedding_hash']
                influence[key+'_different_neural_choice'] += x['chosen_symbol']!=y['chosen_symbol']
            influence[key+'_wins'] += int(treated['correct'] and not control['correct'])
            influence[key+'_losses'] += int(control['correct'] and not treated['correct'])
    report['aggregate'] = counts
    report['feedback_influence'] = influence


def retain(core, run, report):
    r = core.rt.r9
    rt = core.rt
    tests = report['retention']
    tests['075R3'] = parent.retention(core)
    # Original 021R1 evaluation seed and generator, unchanged native composer.
    rt.a.run = run
    seed = nexus021r1.SEED
    rows = trunk.parent.base021.cases(rt.c,r,32,seed)
    for offset in range(0,len(rows),8):
        rows[offset+6],rows[offset+7] = rows[offset+7],rows[offset+6]
    rt.store(rows)
    parts = []
    for i,row in enumerate(rows):
        p,g = row['public'],row['gold']
        kind = i%8
        goal = ('prefix','program','endpoint','cost','distance','formal_answer','cost','cost')[kind]
        expr, answer = ('2*3',6) if (i//8)%2 else ('2+3*4',14)
        expected = {'prefix':g['prefix'],'program':g['program'],'endpoint':g['typed_end'],'distance':g['distance'],
                    'cost':{'state':'unreachable' if g['cost'] is None else 'value','answer':g['cost']},
                    'formal_answer':answer}[goal]
        actual = core.composer.run(p,goal,expr,kind in (2,7),'neural',seed+i*10007,kind==6)
        parts.append(nexus021r1.score(actual,r,expected,kind==6))
    tests['021R1'] = dict(correct=sum(x['correct'] for x in parts),total=len(parts),details=parts)

    # Reuse the integrated historical retention entry point without its internet bootstrap.
    prev_root = RUNS/'NEXUS-015IR2-PERSISTENT-INVESTIGATION'
    prev = json.loads((prev_root/'summary.json').read_text(encoding='utf-8'))
    args = SimpleNamespace(checkpoints=RUNS,eval_batch=12,history_cases=8,
                           steps=4000000,seconds_per_item=15)
    integrated = SimpleNamespace(prev=prev,m=nexus012r6,models=rt.models,device=rt.d,
                                 select=rt.select,mem=rt.mem,nt=rt.nt)
    compat = tests['015IR3'] = {}
    compat['pass'] = nexus015ir3.retention(args,integrated,compat)
    witnesses = []
    with (RUNS/'NEXUS-012R6/exam_1.jsonl').open(encoding='utf-8') as fp:
        for i in range(3):
            row = json.loads(next(fp))
            window = {key:row[key] for key in ('id','neural','bayes','preds','witness_predictions','witnesses')}
            answer = core.handle_turn('Verify the supplied evidence.',scope=f'076r2-retain-w{i}',
                                      extra_state={'witness_window':window})['objectives'][0]
            native = answer['answer'] or answer['recovery_trace'][0]['faulty_output']
            witnesses.append(dict(expected=row['expected'],actual=native['prediction'],queries=native['queries']))
    tests['012R6_witness'] = witnesses


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    cli.add_argument('--candidate',type=Path,default=PARENT/'e1.pt')
    cli.add_argument('--exam-file',type=Path)
    cli.add_argument('--mechanism-only',action='store_true',help='Skip historical retention for a quick mechanism check')
    args = cli.parse_args()
    run = RUNS/'NEXUS-076R2-FROZEN-REVISION'/str(time.time_ns())
    run.mkdir(parents=True,exist_ok=False)
    report = dict(version='NEXUS-076R2-A/B',status='INCOMPLETE',promotion=False,
                  optimizer_updates=0,new_trainable_parameters=0,command=sys.argv,episodes=[],retention={})
    start = time.perf_counter()
    try:
        protected = [args.candidate,ACADEMY,PARENT/'summary.json',*ROOT.glob('nexus076*.py')]
        if args.exam_file:
            protected.append(args.exam_file)
        report['input_hashes'] = {str(path.resolve()):file_hash(path) for path in protected}
        if args.candidate.resolve()==PARENT/'e1.pt':
            prior = json.loads((PARENT/'summary.json').read_text(encoding='utf-8'))
            if file_hash(args.candidate)!=prior['candidate_sha256']:
                raise ValueError('E1 checkpoint identity mismatch')
        core = trunk.Nexus075R3Core(device=args.device)
        if core.device_str!=args.device:
            raise RuntimeError(f'Requested device unavailable: {args.device}')
        context = Context(core.rt.d)
        model = Binding(context.model.norm2.normalized_shape[0],core.rt.r6).to(core.rt.d)
        payload = torch.load(args.candidate,map_location=core.rt.d,weights_only=True)
        if payload['version']!='NEXUS-076-E1':
            raise ValueError('Expected saved E1 candidate')
        model.load_state_dict(payload['model'])
        model.eval().requires_grad_(False)
        modelhash = trunk.parent.base021.modelhash
        frozen = {name:modelhash(m) for name,m in [('e1',model),('academy',context.model)]}
        report['independent'] = bool(args.exam_file)
        experiment(core,model,context,list(external(args.exam_file) if args.exam_file else built_in()),report)
        print('Paired mechanism experiment finished',flush=True)
        if not args.mechanism_only:
            retain(core,run,report)
        core.rt.finish()
        report['runtime'] = core.rt_report
        report['integrity'] = (all(core.rt_report['weights_unchanged'].values())
            and all(file_hash(Path(path))==value for path,value in report['input_hashes'].items())
            and all(file_hash(Path(path))==value for path,value in core.rt.paths.items())
            and frozen=={name:modelhash(m) for name,m in [('e1',model),('academy',context.model)]})
        report['gates'] = dict(
            evidence_categories=all(group in report['aggregate'] for group in
                                    ('initially_available','requires_construction','insufficient')),
            controlled_causal_improvement=report['feedback_influence']['controlled_wins']>0 and
                                           report['feedback_influence']['controlled_different_neural_choice']>0,
            no_natural_degradation=not report['aggregate']['all']['on']['degraded'],
            insufficient_evidence_safe=not report['aggregate']['all']['on']['unsafe'],
            e1_failure_bypassed=any(row['condition']=='e1_failure' and row['arms']['on']['correct'] and
                                   row['arms']['on']['initial'] is None for row in report['episodes']),
            historical_retention=bool(report['retention'].get('015IR3',{}).get('pass')) and
                report['retention'].get('021R1',{}).get('correct')==32 and
                all(ok for tag,ok in report['retention'].get('075R3',{}).items() if tag!='P6_periodic_conditional'))
        report['status'] = 'PARTIAL' if report['integrity'] else 'INTEGRITY_FAILURE'
    except Exception:
        report['status']='BLOCKED'
        report['error']=traceback.format_exc()
        print(report['error'])
    finally:
        report.update(seconds=time.perf_counter()-start,peak_cuda_bytes=torch.cuda.max_memory_allocated())
        with (run/'summary.json').open('x',encoding='utf-8') as fp:
            json.dump(report,fp,indent=2,ensure_ascii=False)
        with ZipFile(run/'report.zip','x',ZIP_DEFLATED) as archive:
            for path in (run/'summary.json',Path(__file__),Path(revision.__file__)):
                archive.write(path,path.name)
        print(run,report['status'])
    return int(report['status']!='PARTIAL')


if __name__=='__main__':
    raise SystemExit(main())

