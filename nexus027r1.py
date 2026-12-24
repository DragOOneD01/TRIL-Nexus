"""NEXUS-027R1: online acquisition of unknown unary mathematical wording.
Extends exact validated 027 memory; uses original 013A/015J/015JR2, IR3,
Academy A1, 015E and native HLR-backed VM. No external LLM or training.
"""
import argparse, json, os, re, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
import nexus027 as b
import nexus015j as web
from nexus015jr2 import GuardedNetwork
ir=b.ir
NAME='NEXUS-027R1-AUTONOMOUS-LINGUISTIC'
ROOT=Path(__file__).resolve().parent
PARENT=Path('runs/NEXUS-027-COGNITIVE-TRANSLATOR/1797450315155314800')
HASHES={'summary.json':'ce81a32733a28bcef9fb0a4f1b34b76a32f5205052ce0628c8f2c5d32dde47e2',
'language_memory_final.jsonl':'bb53cc4e8d31f480e4c0157a265acc6b906c152a5095b9a35bfb35a8babb3a57'}
# Evaluation only. Never consulted by retrieval, extraction or learning.
EXAM=(('square','square'),('double','double'),('predecessor','pred'),
      ('integer square root','sqrt'),('integer binary logarithm','log2'),('integer half','div2'))

def extract(phrase,doc):
    """Generic explicit-example syntax, not a phrase -> operation mapping.
    Strict whole-clause matching; unsupported claims remain unknown.
    """
    term=r'\s+'.join(re.escape(w) for w in b.normalize(phrase).split())
    if not term:return []
    wordnum=r'(?:'+'|'.join(sorted(web.ONES.keys()|web.TENS.keys(),key=len,reverse=True))+r')'
    numberword=wordnum+r'(?:[- ]'+wordnum+r')?'
    n=r'(?:0|[1-9][0-9]{0,2}|'+numberword+r')'
    y=r'(?:0|[1-9][0-9]{0,5}|'+numberword+r')'
    def numeric(t):
        tokens=t.lower().replace('-',' ').split()
        if len(tokens)==2 and not (tokens[0] in web.TENS and web.ONES.get(tokens[1],0) in range(1,10)):return None
        val=web.cardinal(tokens,0)
        return val[0] if val and val[1]==len(tokens) and val[2] else None
    # No extracting a partial number, equation, question or negated assertion.
    pattern=re.compile(r'(?:(?:for example|for instance)[,:]?\s+)?(?:the\s+)?'+term+
        r'(?:\s*\(\s*(?P<paren>'+n+r')\s*\)|(?:\s+of)?\s+(?P<plain>'+n+r'))'
        r'\s*(?:=|is|equals)\s*(?P<out>'+y+r')',re.I)
    out=[]
    # Restrict to a standalone sentence or line. Avoid parsing fragments in a
    # wider unsupported statement, or a line with an ambiguous numeric expression.
    text=doc['text']
    for m in re.finditer(r'[^\n.!?;]+(?:[.!?;]|$)',text):
        raw=m.group(); s=raw.strip()
        if not s or s.endswith('?'):continue
        if s.endswith('.'):
            # Period embedded in a decimal is not a sentence boundary.
            if m.end()<len(text) and text[m.end()].isdigit():continue
            s=s[:-1].rstrip()
        q=pattern.fullmatch(s)
        if not q:continue
        if m.start()>0 and text[m.start()-1]=='.' and m.start()>=2 and text[m.start()-2].isdigit() and raw[:1].isdigit():continue
        v=numeric(q['paren'] or q['plain']); result=numeric(q['out'])
        if v is None or result is None or v>64:continue
        out.append(dict(input=v,output=result,span=raw,start=m.start(),end=m.end(),
            source_url=doc['source_url'],raw_sha256=doc['raw_sha256'],revision=doc['revision'],
            search_sha256=doc.get('search_sha256'),text_format=doc.get('text_format')))
    return out

def infer(x,a,phrase,observations,prior=None):
    """Only observations from the evidence channel enter the original school."""
    pairs={}
    for e in observations:pairs.setdefault(e['input'],set()).add(e['output'])
    result=dict(phrase=phrase,prior=prior,verified=False,acquired=None,observations=observations)
    if any(len(v)!=1 for v in pairs.values()):
        return dict(result,reason='CONTRADICTORY_SOURCE_EXAMPLES')
    if len(pairs)<2:return dict(result,reason='INSUFFICIENT_DISTINCT_INPUTS')
    known={k:next(iter(v)) for k,v in pairs.items()}
    names=sorted(k for k,v in x.mem.items() if len(v['params'])==1)
    candidates={(k,):() for k in names}
    ps=[];tabs=[]
    for i in sorted(known):
        ps.append(SimpleNamespace(id='source-example-'+str(i),query=i,nodes=range(1000000)))
        tabs.append({(k,i):b.execute(x,(k,),i,a) for k in names})
    entry,log=b.school.study(candidates,ps,tabs,lambda j:known[ps[j].query],min(a.study_budget,len(ps)))
    selected=entry.get('program') if entry['status']=='VERIFIED' else None
    # A study may stop early; require every retrieved observation to agree.
    if selected and any(t[selected,p.query]!=known[p.query] for p,t in zip(ps,tabs)):selected=None
    return dict(result,acquired=selected,verified=selected is not None,study=log,
        predictions=[dict(input=p.query,outputs={n:t[n,p.query] for n in names}) for p,t in zip(ps,tabs)],
        reason='SUPPORTED_IN_NATIVE_INVENTORY' if selected else 'NO_UNIQUE_CONSISTENT_NATIVE_MEANING')

def acquire(x,a,lex,sem,net,policy,mem,phrase,serial):
    existing=lex.forward_text(phrase)
    if existing is not None:return dict(phrase=phrase,status='KNOWN',program=existing,network_calls=0)
    # No raw user conversations, only an explicit short mathematical term.
    if not re.fullmatch(r'[A-Za-z]+(?:[ -][A-Za-z]+){0,7}',phrase.strip()):
        return dict(phrase=phrase,status='UNSUPPORTED_WORDING',verified=False,network_calls=0)
    start=net.calls; prior=b.semantic_proposal(sem,lex,phrase)
    found={}; search=[]; errors=[]; evidence=[]; documents=[]
    proposals=web.choose_queries(phrase,sem,2,extra=(phrase+' mathematics example',phrase))
    # Keep the exact phrase as a search candidate independent of Academy.
    queries=list(dict.fromkeys([phrase+' mathematics example']+[p for p,_ in proposals]+[phrase]))[:a.query_limit]
    for q in queries:
        if not net.available:break
        try:
            rows=net.search(web.HOSTS[0],q);search.append(dict(query=q,results=rows))
            for e in rows:found.setdefault((e['host'],e['pageid']),e)
        except Exception as exc:errors.append(str(exc))
    # Investigator sees an inventory of actual retrieved page IDs. Academy orders
    # the public candidates; it does not assert source correctness.
    entries=list(found.values())
    if entries:
        try:
            rank=sem.rank(phrase,[e['title']+' '+e['snippet'] for e in entries])
            entries=[entries[i] for i,_ in rank]
        except Exception as exc:errors.append('ranking: '+str(exc))
    bykey={ir.ident('027R1-discovery', [e['host'],e['pageid'],e['search_sha256']]):e for e in entries}
    scope=ir.ident('027R1-source-examples',[b.normalize(phrase),serial])
    def fetch(k):
        try:
            doc=net.fetch(bykey[k]); obs=extract(phrase,doc);evidence.extend(obs)
            documents.append({key:v for key,v in doc.items() if key!='text'}|dict(text=doc['text'],examples=len(obs)))
            return (2,'EXPLICIT_EXAMPLE:'+str(doc['revision'])+':'+doc['raw_sha256']) if obs else (None,'NO_EXPLICIT_EXAMPLE')
        except Exception as exc:
            errors.append(str(exc));return None,'FETCH_UNAVAILABLE'
    trace=None
    if bykey and net.available:
        trace=ir.adaptive(list(bykey),scope,mem,*policy,fetch,min(a.doc_limit,max(0,net.limit-net.calls)),exhaustive=True)
    result=infer(x,a,phrase,evidence,prior)
    result.update(status='ACQUIRED' if result['verified'] else 'UNRESOLVED',
        network_calls=net.calls-start,search=search,documents=documents,investigation=trace,errors=errors)
    if result['verified']:
        digest=ir.c.digest([b.normalize(phrase),evidence,result['study']])
        lex.record(phrase,result['acquired'],digest);result['evidence_id']=digest
    return result

def fixture(x,a):
    # Synthetic parser/consistency control only. Never written to live memory.
    doc=dict(text='For example, zeta of 3 is 9. Zeta(4) = 16. Zeta of 2 is 4.\n'
                  'If zeta of 5 is 25. Zeta of 6 is 36?\nZeta of 7 is 49.5.\nZeta of 8 is 64 + 1.',
             source_url='synthetic-control',raw_sha256='synthetic',revision=0)
    obs=extract('zeta',doc);res=infer(x,a,'zeta',obs)
    conflict=infer(x,a,'zeta',obs+[dict(input=3,output=8)])
    empty=infer(x,a,'zeta',[])
    return dict(pairs=[(e['input'],e['output']) for e in obs],actual=res['acquired'],
        pass_control=sorted((e['input'],e['output']) for e in obs)==[(2,4),(3,9),(4,16)] and res['acquired']=='square' and not conflict['verified'] and not empty['verified'])

def main():
    os.chdir(ROOT);p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--device',default='cuda',choices=('cuda','cpu','auto'))
    p.add_argument('--parent',type=Path,default=PARENT)
    p.add_argument('--network-budget',type=int,default=42)
    p.add_argument('--query-limit',type=int,default=2)
    p.add_argument('--doc-limit',type=int,default=5)
    p.add_argument('--study-budget',type=int,default=16)
    p.add_argument('--interactive',action='store_true')
    p.add_argument('--term',action='append',default=[],help='Additional unknown term to learn after the graded exam; may be repeated')
    p.add_argument('--offline-control',action='store_true')
    a=p.parse_args()
    b.require(1<=a.network_budget<=90 and 1<=a.query_limit<=4 and 1<=a.doc_limit<=10 and 2<=a.study_budget<=64,'invalid budgets')
    a.previous=b.IR2;a.checkpoints=Path('runs');a.threads=4;a.eval_batch=12;a.history_cases=8
    a.steps=4000000;a.seconds_per_item=15.;a.r2_report=None
    a.run=Path('runs')/NAME/str(time.time_ns());a.run.mkdir(parents=True)
    r=dict(stage=NAME,status='ERROR',weight_updates=0,new_parameters=0,mode='OFFLINE_CONTROL' if a.offline_control else 'LIVE',lessons=[],exam=[])
    try:
        b.require(b.sha(Path(b.__file__))=='cb0d05a192590c6f3de39130c3a58aa258713ec7088b50c82e344d016f1874c5','027 script mismatch')
        for f,d in HASHES.items():b.require(b.sha(a.parent/f)==d,'027 artifact mismatch: '+f)
        parent=ir.c.read(a.parent/'summary.json')
        b.require(parent['status']=='BOUNDED_PASS' and all(parent['gates'].values()),'027 not validated')
        x,h=b.restore(a,r)
        r['protected_before'].update({str(a.parent/f):d for f,d in HASHES.items()})
        sem=web.Semantic(a,x,r)
        models={**x.models,'investigator':x.inv,'premise':x.ver,'evidence':x.ev,'academy':sem.model}
        before={k:b.tensor_hash(v) for k,v in models.items()}
        r['retention_before']=b.native_baseline(x,a,h)
        lex=b.Lexicon(x.mod,x.mod.Journal.restore(a.parent/'language_memory_final.jsonl'))
        old={row.graph[0][1]:lex.lookup(row.graph[0][1]) for row in lex.j.active()}
        r['fixture']=fixture(x,a)
        policy=ir.policies(a,x);mem=ir.EvidenceMemory(x.mod)
        backend=web.Network(a.run/'raw',a.network_budget)
        net=GuardedNetwork(backend,a.network_budget)
        if not a.offline_control:
            # Acquire without expected procedure labels, then freeze before grading.
            for phrase in [t[0] for t in EXAM]:
                z=acquire(x,a,lex,sem,net,policy,mem,phrase,len(r['lessons']))
                r['lessons'].append(z);print(phrase,z['status'],z.get('acquired'),flush=True)
        journal=a.run/'language_memory_final.jsonl';lex.j.save(journal)
        lex=b.Lexicon(x.mod,x.mod.Journal.restore(journal))
        for phrase,op in EXAM:
            if a.offline_control:break
            ans=b.interact(x,lex,phrase,19,a)
            combo=b.interact(x,lex,phrase+' double the value',7,a)
            reverse=lex.reverse((op,'double'))
            roundtrip=lex.forward_text(' '.join(reverse)) if reverse else None
            repeat=lex.forward_text(phrase)
            missing=b.interact(x,lex,phrase,None,a)
            independent=b.interact(x,lex,'unknown independent wording',19,a,native=[op])
            r['exam'].append(dict(phrase=phrase,expected=op,actual=ans,combo=combo,reverse=reverse,
                correct=ans['program']==(op,) and ans['answer']==b.teacher(op,19),
                composed=combo['program']==(op,'double') and combo['answer']==b.grade((op,'double'),7),
                reverse_correct=roundtrip==(op,'double'),persisted=repeat==(op,),
                missing_correct=missing['status']=='MISSING_VALUE' if repeat else missing['status']=='CLARIFY',
                independent_correct=independent['answer']==b.teacher(op,19)))
        if not a.offline_control:
            for phrase in a.term:
                z=acquire(x,a,lex,sem,net,policy,mem,phrase,len(r['lessons']))
                r['lessons'].append(z);print(phrase,z['status'],z.get('acquired'),flush=True)
            lex.j.save(journal)
        if a.interactive and not a.offline_control:
            print('Unknown English term: TRIL searches public evidence. quit = exit.')
            while True:
                try:phrase=input('You > ').strip()
                except (EOFError,KeyboardInterrupt):break
                if phrase.casefold()=='quit':break
                if not phrase:continue
                z=acquire(x,a,lex,sem,net,policy,mem,phrase,len(r['lessons']))
                r['lessons'].append(z);print(z['status'],z.get('acquired'),flush=True)
                if lex.forward_text(phrase) is None:continue
                v=input('Value (blank if unknown) > ').strip()
                if v and (not v.isascii() or not v.isdigit() or len(v)>6):continue
                print(json.dumps(b.interact(x,lex,phrase,int(v) if v else None,a)))
                lex.j.save(journal)
        mem.save(a.run/'online_evidence_journal.jsonl')
        r['network']=dict(calls=net.calls,events=net.events,transport=backend.trace,blocked=net.blocked)
        r['retention_after']=b.native_baseline(x,a,h)
        r['gates']=dict(fixture=r['fixture']['pass_control'],original_language=all(lex.lookup(k)==v for k,v in old.items()),
            native_retention=r['retention_before']==r['retention_after'],
            weights_unchanged=before=={k:b.tensor_hash(v) for k,v in models.items()},
            independent_native=all(z['independent_correct'] for z in r['exam']),
            missing_values=all(z['missing_correct'] for z in r['exam']))
        live=sum(z['status']=='ACQUIRED' for z in r['lessons'][:len(EXAM)])
        correct=sum(z['correct'] and z['composed'] and z['persisted'] and z['reverse_correct'] for z in r['exam'])
        r['counts']=dict(acquired=live,correct_end_to_end=correct,total=len(r['exam']),network_calls=net.calls)
        r['language_memory_sha256']=b.sha(journal)
        safe=all(r['gates'].values())
        r['status']=('OFFLINE_CONTROL_PASS' if safe else 'FAIL') if a.offline_control else (
            'BOUNDED_LIVE_PASS' if safe and live==correct==len(EXAM) else
            'PARTIAL_LIVE' if safe and live>0 and live==correct else 'NO_LIVE_ACQUISITION' if safe and live==0 else 'FAIL')
    except Exception as exc:
        r.update(error=str(exc),traceback=traceback.format_exc());print(r['traceback'],flush=True)
    finally:
        r['protected_unchanged']=all(Path(p).is_file() and b.sha(p)==d for p,d in r.get('protected_before',{}).items()) if r.get('protected_before') else None
        if r['protected_unchanged'] is False:r['status']='INTEGRITY_FAILURE'
        b.write(a.run/'summary.json',r)
        out=a.run.parent.parent/(NAME+'_report_'+a.run.name+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for f in a.run.rglob('*'):
                if f.is_file():z.write(f,str(f.relative_to(a.run)))
            z.write(__file__,'source/nexus027r1.py')
        print(r['status'],r.get('counts'),out,flush=True)
    return int(r['status'] in ('ERROR','INTEGRITY_FAILURE','FAIL'))
if __name__=='__main__':raise SystemExit(main())
