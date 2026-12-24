"""012R: conservative external-data recovery; no retraining or internet expansion.
All answers are scoped to explicitly listed nodes in the supplied graph snapshot.
No imputation, majority-name repair, inferred reciprocal edges, or BFS fallback.
"""
import argparse, csv, io, json, random, re, time, zipfile
from collections import defaultdict, Counter
from dataclasses import dataclass, asdict
from pathlib import Path
import nexus012 as base

ROOT=Path(__file__).resolve().parent
r9=base.r9; r7=base.r7; r6=base.r6; sem=base.sem
MAX_NODE_LOSS=.01; MAX_EDGE_LOSS=.02

def sources():
    return {**base.sources(), **{k:base.file_hash(ROOT/k) for k in ('nexus012r.py','tests/test_nexus012r.py')}}

@dataclass
class Recovery:
    names:dict
    edges:set
    raw_edges:set
    quarantine:dict
    audit:dict

def recover(data, full=True):
    """Strict TSV structure. Only identifiable, local anomalies can be isolated.
    Bad row shape/code or missing continuation identity -> reject the entire import.
    Line numbers refer to physical lines (including quoted records).
    """
    if not 0<len(data)<=base.MAX_BYTES:raise ValueError('invalid body size')
    try:text=data.decode('utf-8-sig');encoding='utf-8-sig'
    except UnicodeDecodeError:text=data.decode('cp1252');encoding='cp1252'
    observations=defaultdict(lambda:defaultdict(list)); raw=set(); evidence=defaultdict(list)
    cur=None;rows=0
    reader=csv.reader(io.StringIO(text),delimiter='\t',strict=True)
    def code_ok(s):return re.fullmatch(r'[0-9]{5}',s) is not None
    for row in reader:
        line=reader.line_num
        if not row or all(not x.strip() for x in row):continue
        if len(row)!=4:raise ValueError(f'line {line}: expected four TSV columns')
        name,code,neighbor,ncode=(x.strip() for x in row)
        if name or code:
            if not code_ok(code):raise ValueError(f'line {line}: invalid county GEOID')
            cur=code;observations[cur][name].append([line,'county'])
        if cur is None or not code_ok(ncode):raise ValueError(f'line {line}: invalid continuation or neighbor GEOID')
        observations[ncode][neighbor].append([line,'neighbor']);rows+=1
        if cur!=ncode:raw.add((cur,ncode));evidence[(cur,ncode)].append(line)
    if full and (len(observations)<3000 or rows<10000):raise ValueError('not full official dataset')
    if not raw:raise ValueError('empty graph')
    reasons=defaultdict(list)
    for code,obs in observations.items():
        if '' in obs:reasons[code].append('missing_name')
        if len(set(obs)-{''})>1:reasons[code].append('conflicting_names')
    asym=sorted((a,b) for a,b in raw if (b,a) not in raw)
    for a,b in asym:
        reasons[a].append('asymmetric_adjacency');reasons[b].append('asymmetric_adjacency')
    quarantine={c:dict(reasons=sorted(set(rs)),observations=dict(sorted(observations[c].items()))) for c,rs in sorted(reasons.items())}
    names={c:next(iter(obs)) for c,obs in observations.items() if c not in quarantine}
    edges={(a,b) for a,b in raw if a in names and b in names}
    removed=sorted(raw-edges)
    node_loss=len(quarantine)/len(observations);edge_loss=len(removed)/len(raw)
    audit=dict(encoding=encoding,source_sha256=base.sha(data),rows=rows,raw_nodes=len(observations),raw_edges=len(raw),retained_nodes=len(names),retained_edges=len(edges),node_loss=node_loss,edge_loss=edge_loss,quarantine=quarantine,removed_edges=[dict(edge=e,lines=evidence[e]) for e in removed],asymmetric_edges=asym,policy=dict(max_node_loss=MAX_NODE_LOSS,max_edge_loss=MAX_EDGE_LOSS,mode='quarantine_no_imputation'))
    if not edges:raise ValueError('no usable graph after quarantine')
    if full and (node_loss>MAX_NODE_LOSS or edge_loss>MAX_EDGE_LOSS):raise ValueError(f'quarantine exceeds budget: nodes={node_loss:.6f}, edges={edge_loss:.6f}')
    if any((b,a) not in edges for a,b in edges):raise RuntimeError('quarantine symmetry invariant')
    return Recovery(names,edges,raw,quarantine,audit)

def scope_gate(recovered,nodes,start,goal):
    """Never silently shrink a requested scope or treat excluded facts as false.
    Even if endpoints are clean, an excluded intermediate may alter shortest distance.
    """
    nodes=set(nodes)
    if not nodes or len(nodes)>16 or start not in nodes or goal not in nodes:return 'invalid_scope',None
    if nodes & recovered.quarantine.keys():return 'quarantined_scope',None
    if not nodes <= recovered.names.keys():return 'unknown_scope',None
    return 'ok',tuple(sorted((a,b) for a,b in recovered.edges if a in nodes and b in nodes))

def scope_challenges(rec,graphs):
    """Exercise the actual quarantine, not only clean sampled graphs.
    No neural inference for rejected queries. No expected answer passed to the gate.
    """
    rows=[]
    for code in sorted(rec.quarantine):
        clean=sorted({b for a,b in rec.raw_edges if a==code and b in rec.names}|{a for a,b in rec.raw_edges if b==code and a in rec.names})
        if not clean:clean=sorted(rec.names)[:2]
        if not clean:raise ValueError('no clean endpoint')
        a=clean[0];b=clean[-1]
        for kind,nodes,start,goal in [('damaged_endpoint',[a,code],a,code),('damaged_intermediate',sorted({a,b,code}),a,b)]:
            status,edges=scope_gate(rec,nodes,start,goal)
            rows.append(dict(kind=kind,scope=nodes,start=start,goal=goal,status=status,inference_called=False,prediction=r6.ABSTAIN if edges is None else None))
    unknown=next((f'{n:05d}' for n in range(100000) if f'{n:05d}' not in rec.names and f'{n:05d}' not in rec.quarantine),None)
    if unknown is not None:
        a=sorted(rec.names)[0];status,e=scope_gate(rec,[a,unknown],a,unknown);rows.append(dict(kind='unknown_endpoint',scope=[a,unknown],start=a,goal=unknown,status=status,inference_called=False,prediction=r6.ABSTAIN if e is None else None))
    for gid,m,es in graphs:
        nodes=sorted(m);status,e=scope_gate(rec,nodes,nodes[0],nodes[-1]);raw=tuple(sorted((a,b) for a,b in rec.raw_edges if a in m and b in m))
        # The surviving scope's relations are exactly those in the original file.
        rows.append(dict(kind='unchanged_clean_scope',graph=gid,scope=nodes,status=status,unchanged=e==raw and e is not None and set(es)=={(m[a],m[b]) for a,b in e}))
    checks=dict(damaged_scope_abstains=all(x['status']=='quarantined_scope' and x['prediction']==r6.ABSTAIN for x in rows if x['kind'].startswith('damaged')),unknown_scope_abstains=all(x['status']=='unknown_scope' and x['prediction']==r6.ABSTAIN for x in rows if x['kind']=='unknown_endpoint'),clean_scope_unchanged=all(x['status']=='ok' and x['unchanged'] for x in rows if x['kind']=='unchanged_clean_scope'))
    return rows,checks

def neural_exam(models,rec,seed,d,bs,root):
    """Two independent samplings of induced subgraphs. BFS scores only afterwards."""
    allrows=[];allgate=[];exam=[]
    for repeat in range(2):
        s=seed+repeat*1000003;graphs=base.county_graphs(rec.names,rec.edges,s);gate,checks=scope_challenges(rec,graphs)
        allgate.extend(dict(exam=repeat+1,**x) for x in gate)
        pubs=[];meta=[];rng=random.Random(s+1)
        for gid,mapping,es in graphs:
            inv={v:k for k,v in mapping.items()};symbols=sorted(inv);nodes=sorted(mapping)
            pairs=[(a,b) for a in symbols for b in symbols if a!=b];rng.shuffle(pairs)
            for a,b in pairs[:24]:
                status,scope=scope_gate(rec,nodes,inv[a],inv[b]);assert status=='ok' and set(es)=={(mapping[x],mapping[y]) for x,y in scope}
                for order,ee in [('base',es),('reverse',es[::-1])]:
                    pubs.append(r7.Input(gid,ee,a,b,'recovered_county_induced_scope',len(symbols),order));meta.append(dict(mapping=inv,scope=nodes,start_name=rec.names[inv[a]],goal_name=rec.names[inv[b]]))
        cache=r7.encode(models['core'],pubs,d,8);data=r6.transitions(models['head'],pubs,cache,d,bs);stats={}
        for mode,budget in [('fixed',15),('learned',15),('learned',3)]:
            preds=[];cost=[]
            for i in range(0,len(pubs),bs):
                p,c,_,_=r6.rollout(tuple(x[i:i+bs] for x in data),mode,models['controller'],r9.REF['thresholds']['learned'],budget,d);preds+=p.tolist();cost+=c.tolist()
            st=Counter(total=len(pubs))
            for q,m,p,c in zip(pubs,meta,preds,cost):
                expected=r7.teacher(q.edges,q.start)[r9.IDX[q.goal]];st['correct']+=p==expected;st['abstain']+=p==r6.ABSTAIN;st['wrong']+=p!=expected and p!=r6.ABSTAIN;st['steps']+=c
                st['reachable']+=expected!=r7.UNREACH;st['unreachable']+=expected==r7.UNREACH
                allrows.append(dict(exam=repeat+1,**asdict(q),**m,mode=mode,budget=budget,prediction=p,expected=expected,steps=c))
            stats[f'{mode}/{budget}']=st
        checks.update(fixed_95=stats['fixed/15']['correct']>=.95*len(pubs),learned_95=stats['learned/15']['correct']>=.95*len(pubs),limited_no_wrong=stats['learned/3']['wrong']==0,full_no_wrong=stats['fixed/15']['wrong']==stats['learned/15']['wrong']==0,reachable_and_unreachable=stats['fixed/15']['reachable']>0 and stats['fixed/15']['unreachable']>0)
        exam.append(dict(seed=s,stats=stats,checks=checks,pass_all=all(checks.values())))
    r9.jsonl(root/'county_predictions.jsonl',allrows);r9.jsonl(root/'scope_audit.jsonl',allgate)
    return dict(exams=exam,records=len(allrows),scope_records=len(allgate),pass_all=all(x['pass_all'] for x in exam))

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-012R'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--audit-only',action='store_true');p.add_argument('--small',action='store_true');p.add_argument('--seed',type=int,default=151319);p.add_argument('--eval-batch',type=int,default=16);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--live',action='store_true');g.add_argument('--snapshot',type=Path);a=p.parse_args(argv)
    if a.eval_batch<1:p.error('invalid eval batch')
    root=a.run;root.mkdir(parents=True,exist_ok=False);t=time.perf_counter();hashes={};status=dict(pass_all=False)
    try:
        if a.live:data,prov=base.fetch()
        else:
            with a.snapshot.open('rb') as f:data=f.read(base.MAX_BYTES+1)
            if len(data)>base.MAX_BYTES:raise ValueError('snapshot too large')
            prov=dict(mode='local_snapshot_unverified_origin',claimed_url=base.URL,sha256=base.sha(data),bytes=len(data))
        (root/'county_adjacency2010.txt').write_bytes(data);base.write_json(root/'external_provenance.json',prov)
        try:base.census_parse(data);strict=dict(status='ok')
        except (ValueError,csv.Error,UnicodeError) as e:strict=dict(status='failed',error=str(e))
        base.write_json(root/'strict_import.json',strict)
        rec=recover(data);base.write_json(root/'recovery_audit.json',rec.audit)
        print('RECOVERY', {k:v for k,v in rec.audit.items() if k not in ('quarantine','removed_edges','asymmetric_edges')},flush=True)
        status.update(strict=strict,recovered=True,quarantined=len(rec.quarantine),retained_nodes=len(rec.names),retained_edges=len(rec.edges))
        if a.audit_only:
            graphs=base.county_graphs(rec.names,rec.edges,a.seed);rows,checks=scope_challenges(rec,graphs);r9.jsonl(root/'scope_audit.jsonl',rows);status.update(audit_only=True,checks=checks,technical_pass=all(checks.values()))
        else:
            d=sem.device_for(a.device);sem.setup(a.seed,d);models,hashes,c=r9.load_models(a,d);base.reset_mem(d)
            status['neural']=neural_exam(models,rec,a.seed,d,a.eval_batch,root)
            for k,h in hashes.items():
                if base.file_hash(a.checkpoints/r9.CHECKPOINTS[k])!=h:raise RuntimeError('checkpoint changed')
            status.update(memory=base.mem(d),checkpoint_hashes_verified=bool(hashes),pass_all=not a.small and bool(hashes) and status['neural']['pass_all'])
        status['live_access']=a.live
    except (OSError,ValueError,csv.Error,UnicodeError,base.http.client.HTTPException) as e:
        status.update(error=str(e),pass_all=False);print('FAILED',str(e),flush=True)
    manifest=dict(seed=a.seed,small=a.small,audit_only=a.audit_only,source_mode='live' if a.live else 'snapshot',sources=sources(),checkpoints=hashes,scope='induced graph over explicitly supplied GEOIDs; no nationwide reachability claim',training=False)
    base.write_json(root/'manifest.json',manifest);status['seconds']=time.perf_counter()-t;status['output_hashes']={f.name:base.file_hash(f) for f in root.iterdir() if f.is_file()};base.write_json(root/'summary.json',status)
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.iterdir()):
            if f.is_file():z.write(f,f.name)
        for k in sources():z.write(ROOT/k,'source/'+k)
    print('REPORT',report,'PASS',status['pass_all'],'AUDIT',status.get('technical_pass'),flush=True)
if __name__=='__main__':main()
