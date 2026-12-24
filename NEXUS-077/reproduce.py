"""NEXUS-077. Replay original 015G/015H acquisition against pinned local source bytes."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import torch
import nexus012r6 as epistemic
import nexus014cr1 as frontend
import nexus015g as g
import nexus015h as h
import nexus015c as c
import nexus015ir3 as ir3
from nexus.learning import setup, device_for

RUNS = ROOT/'runs'
G = RUNS/'NEXUS-015G-AUTONOMOUS-ACQUISITION'
H = RUNS/'NEXUS-015H-CURRICULUM-DISCOVERY'
IR2 = RUNS/'NEXUS-015IR2-PERSISTENT-INVESTIGATION'
IR3 = RUNS/'NEXUS-015IR3-GLOBAL-INVESTIGATION'
MAX_STEPS = 4_000_000
MAX_SECONDS = 15
R9 = epistemic.r.r9
DIAGNOSTICS_G = [['2','*','3'],['5','/','2'],['7','-','3'],['4','+','2']]


def check(condition,message):
    if not condition:
        raise RuntimeError(message)


def write_new(path,value):
    with path.open('x',encoding='utf-8') as fp:
        json.dump(value,fp,ensure_ascii=False,indent=2)


def resource_peak():
    if os.name!='nt':
        import resource
        return dict(peak_working_set_bytes=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)*1024)
    from ctypes import wintypes
    class Counters(ctypes.Structure):
        _fields_ = [('size',wintypes.DWORD),('page_fault_count',wintypes.DWORD)] + [
            (name,ctypes.c_size_t) for name in ('peak_working_set','working_set','quota_peak_paged',
            'quota_paged','quota_peak_nonpaged','quota_nonpaged','commit','peak_commit')]
    counters = Counters()
    counters.size = ctypes.sizeof(counters)
    kernel = ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    psapi = ctypes.WinDLL('psapi',use_last_error=True)
    get = psapi.GetProcessMemoryInfo
    get.argtypes = [wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD]
    get.restype = wintypes.BOOL
    if not get(kernel.GetCurrentProcess(),ctypes.byref(counters),counters.size):
        raise ctypes.WinError(ctypes.get_last_error())
    return dict(peak_working_set_bytes=counters.peak_working_set,peak_process_commit_bytes=counters.peak_commit)


def snapshot_library(path, historical):
    raw = (path/'source.snapshot').read_bytes()
    provenance = c.read(path/'source_provenance.json')
    expected = historical['acquisition_trace'][0]['sha256']
    check(c.sha(path/'source.snapshot')==expected==provenance['sha256'],'Archived source identity mismatch')
    # The original Library offline adapter consumes the exact archived bytes.
    # No restored formal memory, network call or replacement parser enters this source path.
    text = raw.decode('utf-8')
    lib = g.Library(None,fixture=text)
    return lib,dict(historical=provenance,replay_transport='local archived bytes',bytes=len(raw))


def native_selector(models,device,seed):
    def solve(mask):
        edges,starts,goals,size = g.graph_for_mask(mask,seed+int(c.digest(mask)[:8],16))
        jobs = [epistemic.r.r7.Input('formal-branch',edges,x,y,'epistemic',size,'base')
                for x in starts for y in goals]
        answers = frontend.neural_solve(epistemic,models,jobs,device,12)
        return [tuple(answers[i:i+len(goals)]) for i in range(0,len(answers),len(goals))]
    return g.Selector(solve)


def score_after(items,arms):
    for row in items:
        row['expected'] = h.reference(row['expr'])
    return {name:h.grade(items,name) for name in arms}


def run(args,folder,report):
    device = device_for(args.device)
    check(device.type==args.device,f'Requested device unavailable: {args.device}')
    setup(h.SEED,device,threads=4)
    models,hashes,_ = R9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=RUNS),device)
    for model in models.values():
        model.eval().requires_grad_(False)
    before = {name:c.tensor_hash(model) for name,model in models.items()}
    report['loaded_neural_checkpoints'] = hashes
    old_g,old_h = c.read(G/'summary.json'),c.read(H/'summary.json')
    check(old_g['status']=='SYSTEM_FORMAL_ACQUISITION_PASS','Historical 015G report unexpected')
    check(old_h['status']=='SYSTEM_CURRICULUM_DISCOVERY_PASS','Historical 015H report unexpected')
    for base, prior in ((G,old_g),(H,old_h)):
        for file,key in [('formal_memory.json','memory_sha256'),('notation_map.json','notation_sha256')]:
            check(c.sha(base/file)==prior[key],f'Historical artifact identity mismatch: {base/file}')

    print('Replaying original 015G study from an empty formal memory',flush=True)
    g_lib,g_source = snapshot_library(G,old_g)
    g_select = native_selector(models,device,g.SEED)
    reconstructed = {}
    g_log = g.study(g_lib,reconstructed,g_select,DIAGNOSTICS_G,MAX_STEPS,MAX_SECONDS)
    check(g_lib.source_hash==g_source['historical']['sha256'],'015G offline source changed')
    g_notation = g_lib.index[1]
    write_new(folder/'015G_reconstructed_memory.json',reconstructed)
    g_exact = c.digest(reconstructed)==c.digest(c.read(G/'formal_memory.json'))
    report['015G'] = dict(initial_definitions=[],diagnostics=g_log,events=g_lib.events,source=g_source,
                          reproduced_snapshot=g_exact,selector_calls=g_select.calls,selector_trace=g_select.trace,
                          notation=g_notation)
    check(g_exact and c.digest(g_notation)==c.digest(c.read(G/'notation_map.json')),
          'Original 015G state did not reproduce')

    print('Replaying original 015H curriculum with prior 015G memory',flush=True)
    prior = c.read(G/'formal_memory.json')
    prior_hash = c.digest(prior)
    check('pow' not in prior and 'modulo' not in prior,'Acquisition isolation failed')
    lib,source = snapshot_library(H,old_h)
    lib.open('domain discovery: '+h.DOMAIN)
    h.verify_prior(lib,prior)
    selector = native_selector(models,device,h.SEED)
    mem,study = h.organize(lib,prior,selector,MAX_STEPS,MAX_SECONDS,12)
    study_calls = selector.calls
    report['015H'] = dict(initial_definitions=list(prior),source=source,events=lib.events,study=study,
                           new_definitions=sorted(set(mem)-set(prior)),study_selector_calls=study_calls)
    report['015H']['reproduced_snapshot'] = c.digest(mem)==c.digest(c.read(H/'formal_memory.json'))
    check(c.digest(prior)==prior_hash,'Prior memory modified')
    nt = lib.index[1]
    write_new(folder/'015H_committed_memory.json',mem)
    write_new(folder/'015H_notation.json',nt)
    frozen_hash = c.sha(folder/'015H_committed_memory.json')
    write_new(folder/'015H_study.json',study)
    report['015H']['snapshot_hash']=frozen_hash

    # Load E only after freezing the acquired snapshot. Reuse historical assessment as
    # regression and create an additional operand set excluded from historical exams.
    old_g_items = old_g['exam_details']+old_g['fresh_exam_details']
    historical_h = old_h['fresh_exam_details']
    excluded = [row['expr'] for row in old_g_items+historical_h+g_log]
    excluded += [q for queries in study['diagnostic_operands'].values() for q in queries]
    fresh = h.fresh_questions(study['inventory']['eligible'],excluded,77019,8)
    reloaded = c.read(folder/'015H_committed_memory.json')
    reloaded_nt = c.read(folder/'015H_notation.json')
    new_selector = native_selector(models,device,h.SEED)
    before_selector = native_selector(models,device,h.SEED)
    source_only_selector = native_selector(models,device,h.SEED)
    disabled = g.Selector(lambda masks:[tuple(-1 for _ in row) for row in masks])
    symbolic = g.Selector()
    cases = []
    print('Scoring persistence, transfer and native selector controls',flush=True)
    for expr in fresh:
        cases.append(dict(expr=expr, **{
            label:g.attempt(expr,state,solve,notation,MAX_STEPS,MAX_SECONDS)
            for label,state,solve,notation in (
                ('A_pre',prior,before_selector,g_notation),
                ('B_source_only',prior,source_only_selector,nt),
                ('C_committed',mem,selector,nt),
                ('D_reloaded',reloaded,new_selector,reloaded_nt),
                ('selector_disabled',reloaded,disabled,reloaded_nt),
                ('symbolic_control',reloaded,symbolic,reloaded_nt))}))
    arms = ('A_pre','B_source_only','C_committed','D_reloaded','selector_disabled','symbolic_control')
    all_grade = score_after(cases,arms)
    new_cases = [row for row in cases if row['expr'][1] in ('^','mod')]
    report['causal'] = dict(arms=all_grade,new_goals={name:h.grade(new_cases,name) for name in arms},
        cases=cases,E_unseen=dict(seed=77019,disjoint=not {tuple(x) for x in fresh}&{tuple(x) for x in excluded},
                                  by_goal={op:{name:h.grade([row for row in cases if row['expr'][1]==op],name)
                                    for name in arms} for op in nt}),
        cold_015H_selector=new_selector.trace, cold_015H_branch_calls=new_selector.calls,
        study_and_commit_selector=selector.trace,
        evidence_cost=dict(local_source_reads=2,network_requests=0,
                           H_goal_attempts=study['attempts'],G_study_objectives=len(g_log)))
    replay = [dict(expr=row['expr'],prior=row['integrated']['answer'],expected=row['expected'],
                   actual=g.attempt(row['expr'],reloaded,new_selector,reloaded_nt,MAX_STEPS,MAX_SECONDS))
              for row in old_g_items+historical_h]
    report['mathematics_retention'] = dict(total=len(replay),
        correct=sum(r['actual']['answer']==r['expected'] for r in replay),
        lost=sum(r['prior']==r['expected'] and r['actual']['answer']!=r['expected'] for r in replay),
        wrong=sum(r['actual']['answer'] not in (None,r['expected']) for r in replay),rows=replay)

    # A branch mismatch is rejected by the original Selector. Re-run with
    # the native selector in a clean cache; this is a controlled retry.
    faulty = g.Selector(lambda masks:[tuple(16 if bit else 2 for bit in row) for row in masks])
    wrong_first = g.attempt(['3','^','3'],reloaded,faulty,reloaded_nt,MAX_STEPS,MAX_SECONDS)
    correct_retry = g.attempt(['3','^','3'],reloaded,new_selector,reloaded_nt,MAX_STEPS,MAX_SECONDS)
    report['fault_control'] = dict(first=wrong_first,retry=correct_retry,first_trace=faulty.trace,
                                   intervention='replace branch evidence; separate native retry')

    if not args.skip_integrated_retention:
        print('Replaying integrated 015IR3 retention using its own frozen memory',flush=True)
        ir_prior = c.read(IR2/'summary.json')
        for file,key in [('formal_memory.json','memory_sha256'),('notation_map.json','notation_sha256')]:
            check(c.sha(IR2/file)==ir_prior[key],f'Integrated retention mismatch: {file}')
        retained = SimpleNamespace(prev=ir_prior,m=epistemic,models=models,device=device,
                     mem=c.read(IR2/'formal_memory.json'),nt=c.read(IR2/'notation_map.json'),
                     select=native_selector(models,device,ir3.ir.SEED))
        options = SimpleNamespace(checkpoints=RUNS,eval_batch=12,history_cases=8,
                                  steps=MAX_STEPS,seconds_per_item=MAX_SECONDS)
        results = report['integrated_retention'] = {}
        results['matches_parent'] = ir3.retention(options,retained,results)
    report['weights_unchanged'] = {name:c.tensor_hash(model)==before[name] for name,model in models.items()}
    new_goal = report['causal']['new_goals']
    report['gates'] = dict(G_reproduced=g_exact,H_reproduced=report['015H']['reproduced_snapshot'],
        original_prior_preserved=c.digest(prior)==prior_hash,
        cold_persistence=c.sha(folder/'015H_committed_memory.json')==frozen_hash and
            all(row['C_committed']['answer']==row['D_reloaded']['answer'] for row in cases),
        acquisition_gain=new_goal['D_reloaded']['correct']>new_goal['A_pre']['correct']==new_goal['B_source_only']['correct'],
        unseen_disjoint=report['causal']['E_unseen']['disjoint'],
        no_wrong_accept=all_grade['D_reloaded']['wrong']==0,
        verified_wrong_branch=wrong_first['answer'] is None and correct_retry['answer']=='27',
        math_retained=report['mathematics_retention']['lost']==report['mathematics_retention']['wrong']==0,
        integrated_retained=report.get('integrated_retention',{}).get('matches_parent'),
        frozen=all(report['weights_unchanged'].values()))


def input_paths():
    core = [ROOT/f'nexus{name}.py' for name in ('005r6','005r7','006','007','008','009','010','012r6',
        '014cr1','014dr2','015c','015d','015e','015f','015g','015h','015ir2','015ir3','019r1','021r1',
        '071r4r3_growth_grounder','076r2','013a')]
    for directory in (G,H,IR2,IR3):
        core += [directory/name for name in ('summary.json','formal_memory.json','notation_map.json',
                  'source.snapshot','source_provenance.json') if (directory/name).exists()]
    core += [RUNS/path for path in R9.CHECKPOINTS.values()]
    core += [RUNS/path for path in ('NEXUS-005R6/soft_corrupt/selected.pt','NEXUS-012R6/premise_verifier.pt',
        'NEXUS-012R6/exam_1.jsonl','NEXUS-012R6/exam_2.jsonl','NEXUS-014DR2/selected.pt',
        'NEXUS-014DR2/summary.json','NEXUS-015D-PROCEDURAL-ACQUISITION/summary.json',
        'NEXUS-015E-HIERARCHICAL-LEARNING/summary.json','NEXUS-015F-PREREQUISITE-DISCOVERY/summary.json',
        'NEXUS-015F-PREREQUISITE-DISCOVERY/adaptive_memory.json','NEXUS-071R4R13-ACADEMY/selected.pt')]
    return core


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    cli.add_argument('--skip-integrated-retention',action='store_true')
    args = cli.parse_args()
    folder = Path(__file__).resolve().parent/'runs'/str(time.time_ns())
    folder.mkdir(parents=True,exist_ok=False)
    report = dict(version='NEXUS-077',device=args.device,command=sys.argv,status='BLOCKED',
                  neural_parameters_added=0,optimizer_updates=0,promotion=False)
    start = time.perf_counter()
    before = {}
    try:
        paths = input_paths()+[Path(__file__)]
        missing = [str(path) for path in paths if not path.is_file()]
        report['missing_inputs'] = missing
        check(not missing,f'Missing inputs: {missing}')
        before = {str(path.relative_to(ROOT)):c.sha(path) for path in paths}
        run(args,folder,report)
        report['status'] = 'RESEARCH_REPRODUCED' if all(report['gates'].values()) else 'PARTIAL'
    except Exception:
        report['error'] = traceback.format_exc()
        print(report['error'],flush=True)
    finally:
        after = {path:c.sha(ROOT/path) if (ROOT/path).is_file() else None for path in before}
        unchanged = bool(before) and after==before
        if before and not unchanged:
            report['status']='INTEGRITY_FAILURE'
        write_new(folder/'checkpoint_integrity.json',dict(before=before,after=after,unchanged=unchanged,
            scope='Loaded models and direct historical source, memory, retention, test and report inputs. No archive-wide scan.'))
        report.update(seconds=time.perf_counter()-start,peak_cuda_allocated_bytes=torch.cuda.max_memory_allocated(),
                      peak_cuda_reserved_bytes=torch.cuda.max_memory_reserved(),**resource_peak())
        write_new(folder/'summary.json',report)
        print(report['status'],folder,flush=True)
    return int(report['status'] in ('BLOCKED','INTEGRITY_FAILURE'))


if __name__=='__main__':
    raise SystemExit(main())

