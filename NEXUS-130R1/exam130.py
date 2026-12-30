"""NEXUS-130R1 cold examination child."""

import argparse
import gc
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[1:1] = [str(ROOT / name) for name in (
    'NEXUS-130R1', 'NEXUS-130', 'NEXUS-116R1', 'NEXUS-116', 'NEXUS-115',
    'NEXUS-114R1', 'NEXUS-114', 'NEXUS-113R1', 'NEXUS-113', 'NEXUS-112',
    'NEXUS-111R1', 'NEXUS-111', 'NEXUS-110', 'NEXUS-109R1', 'NEXUS-109',
    'NEXUS-108R1', 'NEXUS-108', 'NEXUS-107R2', 'NEXUS-107R1', 'NEXUS-107',
    'NEXUS-106', 'NEXUS-105R1', 'NEXUS-105', 'NEXUS-100R1', 'NEXUS-100',
    'NEXUS-099', 'NEXUS-098', 'NEXUS-097R1', 'NEXUS-097', 'NEXUS-096R1',
    'NEXUS-096', 'NEXUS-095R1', 'NEXUS-095', 'NEXUS-094R2', 'NEXUS-094R1',
    'NEXUS-094', 'NEXUS-093', 'NEXUS-092R1', 'NEXUS-092', 'NEXUS-091R4',
    'NEXUS-091R3', 'NEXUS-091R2', 'NEXUS-081R1', 'NEXUS-081', 'NEXUS-090R4',
    'NEXUS-090R3', 'NEXUS-090R2', 'NEXUS-090R1', 'NEXUS-090', 'NEXUS-088',
    'NEXUS-087', 'NEXUS-086R2', 'NEXUS-086R1', 'NEXUS-086', 'NEXUS-085',
    'NEXUS-083R2-E', 'NEXUS-080-C-R3', '')]

import train130
train130.VERSION = 'NEXUS-130R1'
from corpus091r3 import load, sha, write
from corpus113 import contract_pairs
from exam115 import evaluate_contract, evaluate_open_lexemes
from model115 import parse_metrics
from probes115 import open_lexeme_probes
from realizer116 import evaluate_composed
from train116r1 import restore_source
from train130 import restore130


def examine(release, core, base, lexical, family, head, folder, fit_path,
            prepared, beam):
    run = load(Path(fit_path) / 'training.json')
    exam_file = Path(prepared) / 'exam.json'
    if run.get('training_pid') == os.getpid() or sha(exam_file) != run.get('exam'):
        raise ValueError('Cold exam custody check failed')
    study_combos = {tuple(item) for item in run['study_combos']}
    rows = load(exam_file)
    selection = run['selection']
    source_parse = run['source_parse']
    active, _ = restore130(Path(selection['path']), core, selection['sha256'])
    anchor, _ = restore_source(Path(source_parse['path']), core,
                               source_parse['sha256'])
    for parameter in anchor.parameters():
        parameter.requires_grad_(False)
    anchor.eval()
    parse_active = parse_metrics(active, rows, study_combos)
    parse_anchor = parse_metrics(anchor, rows, study_combos)
    composed = evaluate_composed(active, active, rows, study_combos, width=beam)
    contract = evaluate_contract(active, active, contract_pairs(), beam)
    open_lexeme = evaluate_open_lexemes(active, anchor, open_lexeme_probes())
    realization = composed['realization']
    write(folder / 'custody.json', dict(
        pid=os.getpid(), training_pid=run['training_pid'],
        exam=run['exam'], selection=selection,
        source_parse=source_parse, beam_width=beam))
    write(folder / 'independent-exam.json', dict(
        parse_active=parse_active, parse_anchor=parse_anchor,
        realization=realization, contract=contract,
        open_lexeme=open_lexeme, novel_candidates=composed['novel_candidates']))
    unseen = parse_active.get('by_predicate_class', {}).get('unseen_inflection', {})
    gates = dict(
        parse_exact=parse_active['parse_exact_rate'] >= 0.80,
        novel_parse_exact=parse_active['novel_parse_exact_rate'] >= 0.70,
        unseen_inflection_parse=unseen.get('parse_exact_rate', 0.0) >= 0.70,
        constraints_exact=parse_active['constraints_exact_rate'] >= 0.80,
        arguments=parse_active['arguments_rate'] >= 0.80,
        parse_preserved_ge_anchor=(parse_active['parse_exact_rate']
                                   >= parse_anchor['parse_exact_rate']),
        realize_greedy=realization['greedy']['rate'] >= 0.80,
        realize_beam_faithful=realization['beam_faithful']['rate'] >= 0.80,
        novel_realize_beam_faithful=realization['beam_faithful']['novel_rate'] >= 0.70,
        contract_distinct=(contract['schema_distinct_correct'] == contract['total_pairs']),
        contract_fidelity=(contract['left_fidelity_preserved'] == contract['total_pairs']
                           and contract['right_fidelity_preserved'] == contract['total_pairs']),
        historical_unchanged=core.unchanged(),
    )
    return dict(
        status='DIAGNOSTIC', arm=run.get('arm'), teacher_calls=0, promotion='NONE',
        source_fit_dir=run.get('source_fit_dir'), source_parse=source_parse,
        source_reverse=run.get('source_reverse'), selection=selection,
        parse_active=parse_active, parse_teacher=parse_anchor,
        parse_anchor=parse_anchor, realization=realization,
        contract=contract, open_lexeme=open_lexeme, beam_width=beam,
        novel_candidates=composed['novel_candidates'],
        gates=gates, historical_exam='unchanged',
        note='NEXUS-130R1 fresh-split pair-invariance causal repair cold exam; promotion NONE.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--beam', type=int, choices=(4, 8, 16, 32), default=16)
    parser.add_argument('--fit-dir', type=Path, required=True)
    parser.add_argument('--prepared', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out = args.out.resolve()
    args.fit_dir = args.fit_dir.resolve()
    args.prepared = args.prepared.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    from study091r4 import setup
    start = time.monotonic()
    result = dict(version='NEXUS-130R1', status='FAIL', promotion='NONE',
                  teacher_calls=0, mode='exam',
                  command=[sys.executable, *sys.argv])
    try:
        release, core, base, lexical, family, head = setup(args.device)
        try:
            result.update(examine(
                release, core, base, lexical, family, head, args.out,
                args.fit_dir, args.prepared, args.beam))
        finally:
            del release, core, base, lexical, family, head
            gc.collect()
    except Exception:
        import traceback
        result.update(status='FAIL', error=traceback.format_exc())
    result['seconds'] = time.monotonic() - start
    write(args.out / 'summary.json', result)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
