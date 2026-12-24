"""BR2C: provenance-preserving dependency triage and cognitive source handoff.
Offline only. No imports of cognitive modules, no checkpoints loaded, no training.
"""
import argparse, ast, collections, json, time, zipfile
from pathlib import Path
import nexus014br2a as a
import nexus014br2b as b

SEEDS = ('nexus005r3.py','nexus005r5.py','nexus008.py','nexus012r6.py',
         'nexus013a.py','nexus013dar3.py','nexus013dar4.py','nexus013dar5.py',
         'nexus013dar7.py','nexus013dar8.py','nexus014a.py','nexus/checkpoint.py')
TARGET_FIELDS={'vocabulary':'word','confused':'word','verbs':'verb',
               'grammar':'lesson','collocations':'collocation','idioms':'idiom',
               'phrasal':'phrasal_verb'}
GAPS={'missing':'LOCAL_EVIDENCE_GAP','above_target':'PLACEMENT_REVIEW',
      'mixed':'LEVEL_CONFLICT','mixed_or_unresolved':'DISAMBIGUATION',
      'unassigned':'LEVEL_UNASSIGNED','numeric_unassessed':'NUMERIC_UNASSESSED',
      'target_supported':'EVIDENCE_AVAILABLE'}

def dependency_graph(records, detail):
    byid={r['id']:r for rows in records.values() for r in rows}
    if len(byid)!=sum(map(len,records.values())): raise ValueError('duplicate ids')
    lessons=[]; occurrences=[]; counters=collections.defaultdict(collections.Counter)
    groups=collections.defaultdict(collections.Counter)
    for item in detail:
        r=byid[item['id']]; d=r['data']; target=d.get(TARGET_FIELDS[r['kind']],'')
        lesson={'record_id':r['id'],'kind':r['kind'],'target':target,
                'target_status':'source_declared' if target.strip() else 'unassigned',
                'mastery':'unassessed','dependencies':[]}
        for field,f in item['fields'].items():
            channel=f['channel']; c=counters[channel]
            if not f['applicable']: c['not_applicable']+=1; continue
            hint=b.source_hint(r,field,f['tokens'])
            for i,t in enumerate(f['tokens']):
                ev=b.evidence(t); surface=a.norm(t['surface'])
                anchored=hint is not None and hint['token_index']==i
                # A source anchor describes the lesson's own target, not a resolved sense.
                relation=('NEGATIVE_EVIDENCE_ONLY' if channel=='negative_example'
                          else 'INTRODUCED_BY' if anchored else 'POTENTIAL_PREREQUISITE')
                # No hard ordering edges before context and actual mastery are established.
                action=GAPS[ev]
                if anchored and relation=='INTRODUCED_BY': action='TARGET_REVIEW'
                elif relation=='NEGATIVE_EVIDENCE_ONLY': action='NEGATIVE_ONLY'
                elif channel=='grammar_explanation' and surface in a.META:
                    action='METALANGUAGE_REVIEW'
                entry={'id':f"{r['id']}:{field}:{i}",'record_id':r['id'],
                       'field':field,'channel':channel,'relation':relation,
                       'evidence_state':ev,'triage':action,'mastery':'unassessed',
                       'token':t,'source_hint':hint if anchored else None}
                occurrences.append(entry); lesson['dependencies'].append(entry['id'])
                c['tokens']+=1;c['triage_'+action]+=1;c['relation_'+relation]+=1
                groups[action][(channel,surface)]+=1
        lessons.append(lesson)
    summary={'lessons':len(lessons),'occurrences':len(occurrences),
             'channels':{k:dict(v) for k,v in sorted(counters.items())},
             'triage_groups':{k:{'distinct_channel_surface_pairs':len(v),
                 'occurrences':sum(v.values()),
                 'top':[{'channel':ch,'surface':w,'count':n} for (ch,w),n in v.most_common(30)]}
                 for k,v in sorted(groups.items())},
             'hard_ordering_edges':0,'cycle_validation':'not_applicable_no_hard_ordering',
             'mastery_inferred':False}
    return summary,{'lessons':lessons,'occurrences':occurrences}

def local_imports(tree,path):
    names=set()
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            names.update(x.name for x in node.names)
        elif isinstance(node,ast.ImportFrom):
            if node.level:
                pkg=list(path.parts[:-1]); up=node.level-1
                if up>len(pkg): continue
                pkg=pkg[:len(pkg)-up]
                if node.module: pkg+=node.module.split('.')
                base='.'.join(pkg)
            else: base=node.module or ''
            if base: names.add(base)
            for x in node.names:
                if x.name!='*' and base: names.add(base+'.'+x.name)
    return sorted(n for n in names if n.split('.')[0].startswith('nexus'))

def collect_sources(root,seeds=SEEDS,limit=60):
    root=root.resolve(); queue=collections.deque(seeds); seen=set(); selected={}; errors=[]
    while queue and len(seen)<limit:
        name=queue.popleft()
        if name in seen: continue
        seen.add(name); p=root/name
        try:
            if not p.resolve().is_relative_to(root): raise ValueError('outside project root')
            if p.stat().st_size>2_000_000: raise ValueError('source too large')
            raw=p.read_bytes()
            tree=ast.parse(raw.decode('utf-8-sig'))
        except (OSError,ValueError,UnicodeError,SyntaxError) as e:
            errors.append({'path':name,'error':str(e)}); continue
        selected[name]=raw
        for mod in local_imports(tree,Path(name)):
            q=mod.replace('.','/')
            for candidate in (q+'.py',q+'/__init__.py'):
                if (root/candidate).is_file() and candidate not in seen: queue.append(candidate)
    manifest={'files':[{'path':n,'sha256':a.hashlib.sha256(raw).hexdigest(),
                        'bytes':len(raw)} for n,raw in sorted(selected.items())],
              'missing_or_unreadable':errors,'budget_exhausted':any(n not in seen for n in queue),
              'method':'static_source_only','checkpoints_loaded':False}
    return manifest, selected

def tests():
    def row(id,w,pos='noun',level='A1',**kw):
        return {'id':id,'kind':'vocabulary','level':level,
                'data':{'word':w,'part_of_speech':pos,**kw}}
    records={'fixture':[row('r','book',example='book xyz'),row('v','book','verb'),
                        row('p','plural'),{'id':'g','kind':'grammar','level':'A1',
                        'data':{'lesson':'plural nouns','right':'book','wrong':'xyz','why':'plural xyz'}}]}
    _,detail=a.evaluate(records,'A1')
    s,g=dependency_graph(records,detail)
    occ=g['occurrences']
    def get(id,field,idx=0): return next(x for x in occ if x['id']==f'{id}:{field}:{idx}')
    checks=[
        get('r','example')['relation']=='INTRODUCED_BY',
        get('r','example')['triage']=='TARGET_REVIEW',
        get('r','example')['evidence_state']=='target_supported',
        get('r','example',1)['triage']=='LOCAL_EVIDENCE_GAP',
        get('g','wrong')['triage']=='NEGATIVE_ONLY',
        get('g','why')['triage']=='METALANGUAGE_REVIEW',
        get('g','right')['relation']=='POTENTIAL_PREREQUISITE',
        s['hard_ordering_edges']==0,
        all(x['mastery']=='unassessed' for x in occ),
        len(g['lessons'])==4,
        sum(len(x['dependencies']) for x in g['lessons'])==len(occ),
        len({x['id'] for x in occ})==len(occ),
        dependency_graph(records,detail)==(s,g),
        local_imports(ast.parse('from nexus import checkpoint\nimport nexus008\nimport torch'),Path('test.py'))==['nexus','nexus.checkpoint','nexus008'],
        local_imports(ast.parse('from . import checkpoint'),Path('nexus/foo.py'))==['nexus','nexus.checkpoint']]
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); (root/'nexus1.py').write_text('import nexus2\n',encoding='utf-8')
        (root/'nexus2.py').write_text('import nexus1\n',encoding='utf-8')
        m,f=collect_sources(root,('nexus1.py','missing.py'))
        checks.extend([set(f)=={'nexus1.py','nexus2.py'},len(m['missing_or_unreadable'])==1,
                       not m['budget_exhausted'],collect_sources(root,('nexus1.py',),1)[0]['budget_exhausted']])
    for i,ok in enumerate(checks,1):
        if not ok: raise AssertionError(f'fixture {i}')
    return {'passed':len(checks),'total':len(checks)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline',type=Path,default=Path('runs/NEXUS-014BR1'))
    p.add_argument('--br2b',type=Path,default=Path('runs/NEXUS-014BR2B'))
    p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014BR2C'))
    p.add_argument('--root',type=Path,default=Path('.'))
    p.add_argument('--self-test',action='store_true'); args=p.parse_args()
    result=tests(); print('SELF-TEST',result,flush=True)
    if args.self_test: return
    hashes={n:a.digest(args.baseline/n) for n in a.EXPECTED}
    if hashes!=a.EXPECTED: raise SystemExit('BR1 baseline mismatch')
    records=json.loads((args.baseline/'teaching_records.json').read_text(encoding='utf-8-sig'))
    prior=json.loads((args.br2b/'summary.json').read_text(encoding='utf-8-sig'))
    _,detail=a.evaluate(records,'A1'); replay,_=b.evaluate(records,detail)
    if prior['baseline_hashes']!=hashes or any(replay[k]!=prior[k] for k in ('channels','identity_evidence_cross_tab','anchor_count')):
        raise SystemExit('BR2B replay mismatch')
    summary,graph=dependency_graph(records,detail)
    manifest,sources=collect_sources(args.root)
    summary.update(stage='NEXUS-014BR2C',technical_status='TRIAGE_COMPLETED',
                   baseline_hashes=hashes,br2b_replay_match=True,self_test=result,
                   source_files=len(sources),source_errors=len(manifest['missing_or_unreadable']),
                   source_budget_exhausted=manifest['budget_exhausted'],
                   training_performed=False,neural_inference_performed=False,
                   acquisition_performed=False,cognitive_integration='NOT_DEMONSTRATED',
                   limitations=['Potential prerequisites are not hard ordering edges.',
                                'Target anchors do not prove contextual sense resolution.',
                                'A local evidence gap is not necessarily a missing concept.',
                                'Grouping by surface is only triage, not identity reconciliation.',
                                'Only static source collection; no checkpoint integrity claim.'])
    if hashes!={n:a.digest(args.baseline/n) for n in a.EXPECTED}: raise SystemExit('Baseline changed')
    args.run.mkdir(parents=True,exist_ok=False)
    a.write(args.run/'summary.json',summary)
    a.write(args.run/'dependency_graph_local.json',graph)
    a.write(args.run/'cognitive_source_manifest.json',manifest)
    report=args.run.parent/(args.run.name+'_report_'+str(time.time_ns())+'.zip')
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for name in ('summary.json','cognitive_source_manifest.json'): z.write(args.run/name,name)
        for name,raw in sorted(sources.items()): z.writestr('cognitive_source/'+name,raw)
        z.write(Path(__file__),'source/nexus014br2c.py')
    print('LESSONS',summary['lessons'],'OCCURRENCES',summary['occurrences'],'SOURCE FILES',len(sources))
    print('REPORT',report.resolve())
    print('Review the report source files before sharing. No datasets or weights packaged.')

if __name__=='__main__': main()
