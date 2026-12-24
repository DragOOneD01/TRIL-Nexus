"""Separate local process for alignment fit, prediction, or custodian scoring."""
import argparse
from pathlib import Path

import torch

from academy_io import ROOT,digest,write,read,jsonl,old_e,load_module


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--stage',choices=('fit','predict','assess','retention'),required=True)
    p.add_argument('--device',required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--candidate',type=Path)
    p.add_argument('--fit-dir',type=Path)
    p.add_argument('--pred-dir',type=Path)
    p.add_argument('--exam',type=Path)
    p.add_argument('--track',choices=('oracle','autonomous'))
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    e=old_e()
    brain=e.history.Cognitive(args.device)
    original=brain.engine.academy
    status={}
    holdout=None
    if args.exam:
        holdout=read(args.exam/'seal.json')
        # Study references continue to come from the historical authorized E study.
        original_public,original_private=e.public_inputs,e.private_rows
        def public(split):
            if split!='exam':
                return original_public(split)
            rel='public/exam.jsonl'
            rows=jsonl(e.sealed(args.exam/rel,holdout['sha256'][rel]))
            if len(rows)!=holdout['cases'] or any(set(row)!={'id','text'} for row in rows):
                raise ValueError('Final raw input schema or count mismatch')
            return rows
        def private(split,kind):
            if split!='exam':
                return original_private(split,kind)
            if args.stage=='predict' and (args.track!='oracle' or kind!='oracle_spans'):
                raise RuntimeError('Private labels unavailable in prediction')
            rel=f'custodian/exam_{kind}.jsonl'
            return jsonl(e.sealed(args.exam/rel,holdout['sha256'][rel]))
        e.public_inputs,e.private_rows=public,private
    training_state=None
    if args.candidate:
        from nexus076_e1 import Context
        training_state=torch.load(args.candidate,map_location='cpu',weights_only=True)
        adapter=Context.__new__(Context)
        adapter.device=brain.rt.d
        adapter.model=load_module('academy_alignment_objectives',Path(__file__).with_name('academy_objectives.py')).load_model(
            brain.rt.d,training_state['academy']).eval().requires_grad_(False)
        candidate_before=brain.engine.hash_model(adapter.model)
        brain.engine.academy=adapter
        legacy_load=e.history.load_model
        def historical_081(cognitive, name):
            observed=cognitive.engine.academy
            cognitive.engine.academy=original
            try:
                return legacy_load(cognitive,name)
            finally:
                cognitive.engine.academy=observed
        e.history.load_model=historical_081
    args.split='exam'
    if args.stage=='fit':
        e.fit(brain,args.out,status)
    elif args.stage=='predict':
        e.run_prediction(brain,args,args.out,status)
    elif args.stage=='assess':
        assessor=load_module('academy_final_assessor',ROOT/'NEXUS-083R2-E-R1/assessor_e_r1.py')
        assessor.assess(brain.rt,args,args.out,status,e)
    else:
        suites=load_module('academy_native_retention',ROOT/'NEXUS-081R1/native_stages081.py')
        suites.retention(brain,args.out,args,status)
    if args.candidate and brain.engine.hash_model(adapter.model)!=candidate_before:
        raise RuntimeError('Candidate Academy changed during frozen evaluation')
    brain.engine.academy=original
    if not e.history.frozen_check(brain):
        raise RuntimeError('Historical native or Academy parameters changed')
    status.update(parent_integrity='UNCHANGED',candidate_sha256=digest(args.candidate) if args.candidate else None,
                  exam_sha256=digest(args.exam/'seal.json') if args.exam else None)
    write(args.out/'summary.json',status)


if __name__=='__main__':
    main()
