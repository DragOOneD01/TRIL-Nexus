"""NEXUS-083 owner-run cartography. No optimizer or alignment runtime."""
import argparse
from datetime import datetime,timezone
import gc
import importlib.util
import json
from pathlib import Path
import sys
import time
import traceback
from zipfile import ZipFile,ZIP_DEFLATED

import torch

HERE=Path(__file__).resolve().parent
sys.path[1:1]=[str(HERE.parent/x) for x in ('NEXUS-081R4','NEXUS-081R1')]
from bridge081 import Cognitive,ROOT,file_hash,write
from examiner081 import same,reverse_interpret
from translator081 import Translator
from cognition081r4 import compose
from capture083 import academy,native,translator
from intervene083 import native_rectangles,semantic_patches
from metrics083 import figure,geometry_figure,layer_metrics,matched_geometry,role_geometry

VERSION='NEXUS-083'
MANIFEST=json.loads((HERE/'parent_manifest.json').read_bytes())
DEFAULT=('081R1-bidirectional','081R2-control','081R3-progressive','081R3-R1-progressive')


def read(path):
    return json.loads(path.read_bytes())


def study():
    m=read(HERE/'study_manifest.json')
    out=[]
    for split,digest in m['sha256'].items():
        source=HERE/f'{split}_cases.json'
        if file_hash(source)!=digest:
            raise ValueError(f'Sealed study artifact changed: {split}')
        out.extend(read(source))
    return out


def protect():
    out={}
    for rel,digest in MANIFEST['artifacts'].items():
        p=ROOT/rel
        if not p.is_file() or file_hash(p)!=digest:
            raise ValueError(f'Protected dependency mismatch: {rel}')
        out[str(p)]=digest
    return out


def load_model(cognitive,name):
    path=ROOT/MANIFEST['translators'][name]
    record=torch.load(path,map_location='cpu',weights_only=True)
    model=Translator(record['vocabulary'],cognitive.engine.academy).to(cognitive.rt.d)
    model.load_state_dict(record['model'])
    model.eval().requires_grad_(False)
    return model,dict(path=str(path),version=record['version'],arm=record['arm'],step=record['step'],
                      sha256=MANIFEST['artifacts'][MANIFEST['translators'][name]],
                      parameters=sum(p.numel() for p in model.parameters()))


def tensor_file(path,record):
    with path.open('xb') as f:
        torch.save(record,f)


def stages(rows):
    return {key:value['stages'] for key,value in rows.items()}


def frozen_check(cognitive):
    e=cognitive.engine
    return (all(e.hash_model(m)==cognitive.rt.before[key] for key,m in cognitive.rt.allmodels.items())
            and e.extra_before==[e.hash_model(m) for m in (e.academy.model,e.verifier)])


def historical_signal():
    # A recorded R4 recurrence trace. This is a fixed diagnostic signal only.
    path=ROOT/'NEXUS-081R4/runs/recovery-20261220T152123-1797780083263597600/sealed_recovery_predictions.json'
    if not path.is_file():
        return None,None
    for row in read(path):
        r6=row['trace'].get('r6',{})
        if row['arm']=='integrated' and r6.get('accepted'):
            return [1.,1.,r6['base_mass'],r6['reinjected_mass'],1.,r6['native_008_logit']],dict(
                source=str(path),case=row['id'],condition='stored accepted reproduction signal')
    return None,None


def native_grade(row,result):
    if not result['frontier_observed']:
        return None
    if row['plan'] is not None:
        return bool(result['executed'] and result['actual']==row['expected'])
    if row['kind']=='relation':
        return result['executed'] and len(result['actual'])==len(row['frames']) and all(
            item=='VERIFIED' for item in result['actual'])
    if row['kind']=='polarity':
        status='EXECUTED' if row['frames'][0][-1] else 'UNRESOLVED'
        return bool(result['executed'] and result['actual']==[status])
    if row['expected'] is None:
        queries=[d for d in result['result']['decisions'] if d['frame'][0]=='@count']
        return bool(result['executed'] and not result['result']['outputs'] and queries and
                    all(d['native']['status']=='UNRESOLVED' for d in queries))
    return None


def collect(cognitive,folder,rows,models,report):
    ac={}
    hrl={}
    for i,row in enumerate(rows):
        if i%18==0:
            print(f"Native reference and Academy {i}/{len(rows)}",flush=True)
        a=academy(cognitive.engine.academy,row)
        n=native(cognitive,row)
        n['behavior']['reference_correct']=native_grade(row,n['behavior'])
        ac[row['id']]=a
        hrl[row['id']]=n
    tensor_file(folder/'academy-activations.pt',ac)
    tensor_file(folder/'frontier-activations.pt',hrl)
    native_outputs={key:d['behavior'] for key,d in hrl.items()}
    write(folder/'native_reference.json',native_outputs)
    acs,hs=stages(ac),stages(hrl)
    metrics={'Academy':layer_metrics(rows,acs),'Frontier':layer_metrics(rows,hs)}
    correspondences={'Academy × Frontier':matched_geometry(rows,acs,hs)}
    by_role={'Academy × Frontier':role_geometry(rows,acs,hs,'academy.pass2.norm','native.019R1.embed')}
    signal,origin=historical_signal()
    report.update(recurrence_projection_diagnostic=origin,native_cases=len(rows),
                  frontier_observed=sum(d['frontier_observed'] for d in native_outputs.values()),
                  native_correct=sum(d['reference_correct'] is True for d in native_outputs.values()),
                  native_graded=sum(d['reference_correct'] is not None for d in native_outputs.values()),
                  controller_calls=sum(d['frontier']['calls'] for d in native_outputs.values()),
                  exploration_steps=sum(d['frontier']['steps'] for d in native_outputs.values()))
    for name in models:
        model,identity=load_model(cognitive,name)
        initial=cognitive.engine.hash_model(model)
        captured={}
        print('Translator',name,flush=True)
        for row in rows:
            captured[row['id']]=translator(model,row,signal,ac[row['id']]['context'])
        tensor_file(folder/f'{name}-activations.pt',captured)
        free=[]
        for row in rows:
            got=captured[row['id']]
            output=got['free']
            comparable=row['frames'] is not None
            free.append(dict(id=row['id'],axis=row['axis'],split=row['split'],
                             exact=same(output['frames'],row['frames']) if comparable and output else None,
                             free=output,teacher=got['teacher'],comparable=comparable))
        write(folder/f'{name}-decoding.json',dict(checkpoint=identity,rows=free))
        ds=stages(captured)
        scores=layer_metrics(rows,ds)
        metrics[name]=scores
        correspondences[name+' × Academy']=matched_geometry(rows,ds,acs)
        correspondences[name+' × Frontier']=matched_geometry(rows,ds,hs)
        by_role[name+' × Academy']=role_geometry(rows,ds,acs,'translator.encoder','academy.pass2.norm')
        by_role[name+' × Frontier']=role_geometry(rows,ds,hs,'translator.encoder','native.019R1.embed')
        if cognitive.engine.hash_model(model)!=initial:
            raise RuntimeError('Frozen translator state changed')
        del model,captured,ds
        gc.collect()
        if cognitive.rt.d.type=='cuda':
            torch.cuda.empty_cache()
    write(folder/'layer_metrics.json',metrics)
    write(folder/'cross_space_geometry.json',correspondences)
    write(folder/'role_and_occurrence_geometry.json',by_role)
    figure(folder/'layer_semantics.svg',metrics)
    geometry_figure(folder/'cross_space_cka.svg',correspondences)
    report.update(status='MEASURED_CARTOGRAPHY',checkpoints=models,
                  cartographic_verdict='MEASURED_OWNER_REVIEW',alignment='CONDITIONAL_PENDING',
                  frontier_semantic_exploration='CONDITIONAL_PENDING',communication='SEPARATE_EXAM_REQUIRED')


def raw_exam(cognitive,folder,rows,name,report):
    model,identity=load_model(cognitive,name)
    requests=[dict(id=r['id'],text=r['text']) for r in rows if r['split']=='exam']
    write(folder/'raw_public_questions.json',requests)
    outputs=[]
    with torch.no_grad():
        for request in requests:
            hypothesis=model.forward_proposal(request['text'])
            result,independent,dispatch=compose(cognitive,hypothesis['frames'],(),(),request['id'])
            answer=model.reverse(result['outputs']).get('text')
            outputs.append(dict(**request,interpretation=hypothesis,native=result,frontier=dispatch,answer=answer))
    write(folder/'sealed_raw_predictions.json',outputs)
    targets={r['id']:r for r in rows}
    evaluated=[]
    for output in outputs:
        ref=targets[output['id']]
        realized=reverse_interpret(output['answer'],response=True)
        expected=ref['expected']
        direct=output['interpretation']['frames']
        status=('language_or_transport' if ref['frames'] is None or not same(direct,ref['frames'])
                else 'native_or_realization' if expected is not None and not output['answer'] else 'measured')
        evaluated.append(dict(id=output['id'],axis=ref['axis'],exact_frames=same(direct,ref['frames']) if ref['frames'] is not None else None,
                              quantity_answer_correct=bool(realized and len(realized)==1 and realized[0][0]=='@value'
                              and realized[0][3]==expected
                              and tuple(str(v).casefold() for v in realized[0][1:3])==tuple(
                                  str(v).casefold() for v in ref['frames'][-1][1:3]))
                              if expected is not None and ref['frames'] and ref['frames'][-1][0]=='@count' else None,
                              abstained_when_quantity_missing=(not output['answer'] and not output['native']['outputs'])
                              if ref['axis'] in ('insufficient','ownership') and expected is None else None,
                              diagnostic=status,native_plan_supported=ref['plan'] is not None,
                              expected_quantity=expected))
    write(folder/'raw_grades.json',evaluated)
    known=[r for r in evaluated if r['quantity_answer_correct'] is not None]
    report.update(status='MEASURED_RAW_EXAM',checkpoint=identity,synthetic_cases=len(requests),
                  human_authored_cases=0,correct_answers=sum(x['quantity_answer_correct'] for x in known),
                  independently_scorable_answers=len(known),alignment='NOT_RUN')


def resource_peak():
    spec=importlib.util.spec_from_file_location('nexus083_resources',ROOT/'NEXUS-077/reproduce.py')
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.resource_peak()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',required=True,choices=('cartography','interventions','raw','retention'))
    parser.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    parser.add_argument('--checkpoint',choices=(*MANIFEST['translators'],'all'),action='append')
    args=parser.parse_args()
    default=DEFAULT if args.mode=='cartography' else ('081R3-R1-progressive',)
    wanted=args.checkpoint or default
    if 'all' in wanted:
        wanted=tuple(MANIFEST['translators'])
    if args.mode in ('interventions','raw') and len(wanted)!=1:
        parser.error('This mode expects one checkpoint')
    folder=HERE/'runs'/f'{args.mode}-{datetime.now(timezone.utc):%Y%m%dT%H%M%S}-{time.time_ns()}'
    folder.mkdir(parents=True,exist_ok=False)
    report=dict(version=VERSION,mode=args.mode,status='BLOCKED',promotion='PENDING',device=args.device,
                optimizer_updates=0,new_architecture_parameters=0,trainable_historical_parameters=0,
                diagnostic_fits='CPU ridge quantity probe only in cartography',command=[sys.executable,*sys.argv])
    begin=time.monotonic()
    pinned={}
    try:
        pinned=protect()
        rows=study()
        brain=Cognitive(args.device)
        pinned.update(brain.rt.paths)
        if args.device=='cuda':
            torch.cuda.reset_peak_memory_stats()
        if args.mode=='cartography':
            collect(brain,folder,rows,wanted,report)
        elif args.mode=='interventions':
            model,identity=load_model(brain,wanted[0])
            digest=brain.engine.hash_model(model)
            changes=semantic_patches(model,brain,rows)
            rectangles=native_rectangles(brain)
            write(folder/'semantic_activation_interventions.json',changes)
            write(folder/'native_019R1_interventions.json',rectangles)
            if brain.engine.hash_model(model)!=digest:
                raise RuntimeError('Translator changed during activation intervention')
            report.update(status='MEASURED_CAUSAL_DIAGNOSTICS',checkpoint=identity,semantic_interventions=len(changes),
                          semantic_frame_changes=sum(x['frames_changed'] for x in changes),native_output_changes=sum(
                              x['native_outputs_changed'] for x in changes),
                          rectangles={key:dict(correct=sum(x['correct'] for x in val),total=len(val))
                                      for key,val in rectangles.items()})
        elif args.mode=='raw':
            raw_exam(brain,folder,rows,wanted[0],report)
        else:
            from native_stages081 import retention
            retention(brain,folder,args,report)
        report['parent_weights_unchanged']=frozen_check(brain)
        if not report['parent_weights_unchanged']:
            report['status']='BLOCKED'
    except Exception as exc:
        report.update(status='BLOCKED',error=str(exc),traceback=traceback.format_exc())
        print(report['traceback'],file=sys.stderr)
    finally:
        if pinned:
            changes=[p for p,h in pinned.items() if not Path(p).is_file() or file_hash(Path(p))!=h]
            write(folder/'integrity.json',dict(before=pinned,changed=changes))
            report['parent_integrity']='FAIL' if changes else 'UNCHANGED'
            if changes:
                report['status']='BLOCKED'
        report.update(elapsed_seconds=time.monotonic()-begin,**resource_peak())
        report['activation_bytes']=sum(p.stat().st_size for p in folder.glob('*-activations.pt'))
        if args.device=='cuda' and torch.cuda.is_available():
            report.update(cuda_peak_allocated=torch.cuda.max_memory_allocated(),
                          cuda_peak_reserved=torch.cuda.max_memory_reserved())
        write(folder/'summary.json',report)
        with ZipFile(folder/'report.zip','x',ZIP_DEFLATED,compresslevel=4) as archive:
            for p in sorted(folder.iterdir()):
                if p.is_file() and p.name!='report.zip':
                    archive.write(p,'run/'+p.name)
            for p in sorted(HERE.iterdir()):
                if p.is_file() and p.suffix in ('.md','.py','.json'):
                    archive.write(p,'source/'+p.name)
        print(report['status'],folder,flush=True)
    return int(report['status']=='BLOCKED')


if __name__=='__main__':
    sys.exit(main())
