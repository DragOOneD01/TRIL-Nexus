"""BR2B: offline evidence reconciliation and frozen cognitive interface discovery.
Requires the unchanged BR2A script beside this file; no model execution or downloads.
"""
import argparse, ast, collections, hashlib, json, time, zipfile
from pathlib import Path
import nexus014br2a as a


def evidence(node, target='A1'):
    """Classify candidate-level evidence independently of identity and mastery."""
    if 'alternatives' in node:
        alternatives = [[evidence(c, target) for c in opt['components']] for opt in node['alternatives']]
        if not alternatives or any(not x for x in alternatives): return 'missing'
        states = [combine(x, conjunction=True) for x in alternatives]
        return combine(states)
    cs=node.get('candidates', [])
    if not cs: return 'numeric_unassessed' if node['status']=='numeric_unassessed' else 'missing'
    states=[]
    for c in cs:
        levels=set(c['levels']) & set(a.LEVELS)
        low=any(a.LEVELS.index(x)<=a.LEVELS.index(target) for x in levels)
        high=any(a.LEVELS.index(x)>a.LEVELS.index(target) for x in levels)
        states.append('mixed' if low and high else 'target_supported' if low else 'above_target' if high else 'unassigned')
    return combine(states)


def combine(states, conjunction=False):
    s=set(states)
    if not s: return 'missing'
    if s=={'target_supported'}: return 'target_supported'
    if conjunction and 'missing' in s: return 'missing'
    if conjunction and s<= {'target_supported','above_target'} and 'above_target' in s: return 'above_target'
    if len(s)==1: return states[0]
    return 'mixed_or_unresolved'


def source_hint(record, field, tokens):
    """A source's teaching target is an anchor, not a contextual prediction."""
    if field!='example' or record['kind'] not in {'vocabulary','confused'}: return None
    d=record['data']; head=a.norm(d.get('word','')); pos=a.pos_family(d.get('part_of_speech',''))
    if not head or pos=='unspecified' or not a.TOKEN.fullmatch(head): return None
    hits=[]
    for i,t in enumerate(tokens):
        if a.norm(t['surface'])!=head: continue
        matches=[c for c in t.get('candidates',[]) if c['lemma']==head and c['pos']==pos and record['id'] in c['evidence']]
        if matches: hits.append((i,matches))
    if len(hits)!=1: return None
    i,cs=hits[0]; return {'token_index':i,'lemma':head,'pos':pos,'source_id':record['id'],'candidate_count':len(cs),'other_candidates':len(tokens[i].get('candidates',[]))-len(cs),'status':'source_aligned_not_contextually_verified'}


def interfaces(root):
    """AST-only discovery; no import of repository modules, no loading weights."""
    names=('semantic','epistem','verif','frontier','binding','hlr','cartograph','acquir','checkpoint','recover','associat')
    paths=list(root.glob('nexus*.py'))
    if (root/'nexus').is_dir(): paths+=list((root/'nexus').rglob('*.py'))
    out=[]; errors=[]
    for p in sorted(set(paths)):
        if p.name.startswith('nexus014br2'): continue
        try:
            if p.stat().st_size>2_000_000: continue
            tree=ast.parse(p.read_text(encoding='utf-8-sig'))
        except (OSError,UnicodeError,SyntaxError) as e:
            errors.append({'path':str(p.relative_to(root)),'error':str(e)}); continue
        matches=[]
        def scan(nodes, owner=''):
            for n in nodes:
                if isinstance(n,ast.ClassDef): scan(n.body,n.name+'.')
                elif isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
                    qualified=owner+n.name
                    if any(w in (p.stem+' '+qualified).lower() for w in names):
                        matches.append({'name':qualified,'line':n.lineno,'signature':ast.unparse(n.args),'returns':ast.unparse(n.returns) if n.returns else None})
        scan(tree.body)
        if matches: out.append({'path':str(p.relative_to(root)),'callables':matches})
    return {'method':'static_ast_only','modules':out,'errors':errors,'neural_inference_performed':False}


def evaluate(records,detail):
    byid={r['id']:r for rows in records.values() for r in rows}
    if len(byid)!=sum(map(len,records.values())): raise ValueError('duplicate record identifiers')
    metrics=collections.defaultdict(collections.Counter); pairs=collections.Counter(); hints=[]; local=[]
    for item in detail:
        r=byid[item['id']]
        for field,f in item['fields'].items():
            ch=f['channel']; m=metrics[ch]; m['fields']+=1
            if not f['applicable']: m['not_applicable']+=1; continue
            m['applicable']+=1; states=[]; ts=f['tokens']
            for t in ts:
                s=evidence(t); states.append(s); m['tokens']+=1; m['evidence_'+s]+=1
                pairs[(ch,t['status'],s)]+=1
                if t['status']=='ambiguous_identity' and s=='target_supported': m['ambiguous_identity_all_target_supported']+=1
                if any(c['method']=='authored_rule_candidate' for c in t.get('candidates',[])): m['tokens_with_rule_candidates']+=1
                if t.get('morphology_ambiguous'): m['morphology_ambiguous']+=1
                if any(any(l not in a.LEVELS for l in c['levels']) for c in t.get('candidates',[])): m['tokens_with_unassigned_source_labels']+=1
            m['all_tokens_target_supported']+=all(s=='target_supported' for s in states)
            m['strict_covered_br2a']+=f['strict_covered']; m['candidate_covered_br2a']+=f['candidate_covered']
            hint=source_hint(r,field,ts)
            if hint:
                m['source_target_anchors']+=1; m['anchors_with_other_candidates']+=hint['other_candidates']>0
                hints.append(hint)
            local.append({'record_id':r['id'],'field':field,'channel':ch,'token_evidence':states,'source_hint':hint,'mastery':'unassessed'})
    return {'channels':{k:dict(v) for k,v in metrics.items()},'identity_evidence_cross_tab':[{'channel':ch,'br2a_status':st,'evidence':ev,'count':n} for (ch,st,ev),n in sorted(pairs.items())],'anchor_count':len(hints),'limitations':['Target-supported means every represented alternative has target-level evidence and no explicit above-target evidence; it does not imply sense resolution, grammatical mastery or sentence readiness.','Unassigned labels are tracked separately and do not contradict assigned labels by themselves.','Rule-derived candidates remain unverified; source anchors are metadata, not neural decisions.','No contextual parser or neural inference executed.']},local


def tests():
    def c(*ls): return {'levels':ls}
    def n(*cs): return {'status':'ambiguous_identity','candidates':cs}
    examples=[(n(c('A1'),c('A1')),'target_supported'),(n(c('A1','B1')),'mixed'),(n(c('A1','UNASSIGNED')),'target_supported'),(n(c('A1'),c('B1')),'mixed_or_unresolved'),(n(c('UNASSIGNED')),'unassigned'),(n(c('A2'),c('B2')),'above_target'),({'status':'missing','candidates':[]},'missing'),({'status':'numeric_unassessed','candidates':[]},'numeric_unassessed'),({'alternatives':[{'components':[n(c('A1')),n(c('A1'))]}]},'target_supported'),({'alternatives':[{'components':[n(c('A1')),{'status':'missing','candidates':[]}]}]},'missing'),({'alternatives':[{'components':[n(c('A1'))]},{'components':[n(c('B1'))]}]},'mixed_or_unresolved')]
    for x,want in examples:
        assert evidence(x)==want,(x,evidence(x),want)
    r={'id':'r','kind':'vocabulary','data':{'word':'book','part_of_speech':'noun'}}
    tok={'surface':'book','candidates':[{'lemma':'book','pos':'noun','evidence':['r']},{'lemma':'book','pos':'verb','evidence':['v']}]}
    assert source_hint(r,'example',[tok])['other_candidates']==1
    assert source_hint(r,'example',[tok,tok]) is None
    assert source_hint(r,'meaning',[tok]) is None
    assert source_hint({**r,'id':'other'},'example',[tok]) is None
    return {'passed':len(examples)+4,'total':len(examples)+4}


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--baseline',type=Path,default=Path('runs/NEXUS-014BR1')); p.add_argument('--br2a',type=Path,default=Path('runs/NEXUS-014BR2A')); p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014BR2B')); p.add_argument('--root',type=Path,default=Path('.')); p.add_argument('--self-test',action='store_true'); args=p.parse_args()
    result=tests(); print('SELF-TEST',result,flush=True)
    if args.self_test: return
    actual={n:a.digest(args.baseline/n) for n in a.EXPECTED}
    if actual!=a.EXPECTED: raise SystemExit('BR1 baseline mismatch')
    records=json.loads((args.baseline/'teaching_records.json').read_text(encoding='utf-8-sig'))
    prior=json.loads((args.br2a/'summary.json').read_text(encoding='utf-8-sig'))
    replay,detail=a.evaluate(records,'A1')
    if any(replay[k]!=prior[k] for k in ('channels','record_counts','legacy_recomputed')) or prior['baseline_hashes']!=actual: raise SystemExit('BR2A replay mismatch')
    summary,local=evaluate(records,detail); discovered=interfaces(args.root.resolve())
    summary.update(stage='NEXUS-014BR2B',technical_status='AUDIT_COMPLETED',self_test=result,baseline_hashes=actual,br2a_replay_match=True,training_performed=False,neural_inference_performed=False,acquisition_performed=False,mastery_inferred=False,cognitive_integration='NOT_DEMONSTRATED',interface_modules=len(discovered['modules']))
    if actual!={n:a.digest(args.baseline/n) for n in a.EXPECTED}: raise SystemExit('Baseline changed')
    args.run.mkdir(parents=True,exist_ok=False)
    a.write(args.run/'summary.json',summary); a.write(args.run/'interface_inventory.json',discovered); a.write(args.run/'evidence_local.json',local)
    report=args.run.parent/(args.run.name+'_report_'+str(time.time_ns())+'.zip')
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for name in ('summary.json','interface_inventory.json'): z.write(args.run/name,name)
        z.write(Path(__file__),'source/nexus014br2b.py')
    print(json.dumps(summary['channels'],indent=2)); print('REPORT',report.resolve())

if __name__=='__main__': main()
